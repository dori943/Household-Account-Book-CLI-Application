"""Command line interface for the household account book application."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional, Sequence

from budget_app.decorators import handle_errors
from budget_app.service import BudgetService
from budget_app.utils import format_transaction_row, print_transaction_header
from budget_app.validators import (
    parse_tags,
    validate_amount,
    validate_category,
    validate_date,
    validate_type,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="budget_app",
        description="가계부 CLI 애플리케이션",
    )
    parser.add_argument(
        "--data-dir",
        default="./data",
        help="데이터 저장 폴더 경로 (기본값: ./data)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("add", help="거래 추가 (대화형 입력)")

    list_parser = subparsers.add_parser("list", help="최신순 거래 목록 조회")
    list_parser.add_argument("--limit", type=int, default=20, help="출력 건수")

    search_parser = subparsers.add_parser("search", help="조건별 거래 검색")
    search_parser.add_argument("--from", dest="date_from", help="시작 날짜 (YYYY-MM-DD)")
    search_parser.add_argument("--to", dest="date_to", help="종료 날짜 (YYYY-MM-DD)")
    search_parser.add_argument("--category", help="카테고리")
    search_parser.add_argument("--type", dest="txn_type", help="income 또는 expense")
    search_parser.add_argument("--q", dest="keyword", help="메모 키워드")
    search_parser.add_argument("--tag", help="태그")

    summary_parser = subparsers.add_parser("summary", help="월별 요약")
    summary_parser.add_argument("--month", required=True, help="대상 월 (YYYY-MM)")
    summary_parser.add_argument("--top", type=int, default=5, help="카테고리 TOP N")

    budget_parser = subparsers.add_parser("budget", help="예산 설정/조회")
    budget_subparsers = budget_parser.add_subparsers(dest="budget_action", required=True)
    budget_set_parser = budget_subparsers.add_parser("set", help="월 예산 설정")
    budget_set_parser.add_argument("--month", required=True, help="대상 월 (YYYY-MM)")
    budget_set_parser.add_argument("--amount", required=True, type=int, help="예산 금액")
    budget_get_parser = budget_subparsers.add_parser("get", help="월 예산 조회")
    budget_get_parser.add_argument("--month", required=True, help="대상 월 (YYYY-MM)")

    category_parser = subparsers.add_parser("category", help="카테고리 관리")
    category_subparsers = category_parser.add_subparsers(dest="category_action", required=True)
    category_subparsers.add_parser("list", help="카테고리 목록")
    category_add_parser = category_subparsers.add_parser("add", help="카테고리 추가")
    category_add_parser.add_argument("name", help="카테고리 이름")
    category_remove_parser = category_subparsers.add_parser("remove", help="카테고리 삭제")
    category_remove_parser.add_argument("name", help="카테고리 이름")

    update_parser = subparsers.add_parser("update", help="거래 수정 (옵션 기반)")
    update_parser.add_argument("--id", required=True, dest="transaction_id", help="거래 ID")
    update_parser.add_argument("--date", help="날짜 (YYYY-MM-DD)")
    update_parser.add_argument("--type", dest="txn_type", help="income 또는 expense")
    update_parser.add_argument("--category", help="카테고리")
    update_parser.add_argument("--amount", type=int, help="금액")
    update_parser.add_argument("--memo", help="메모")
    update_parser.add_argument("--tags", help="쉼표로 구분한 태그")

    delete_parser = subparsers.add_parser("delete", help="거래 삭제")
    delete_parser.add_argument("--id", required=True, dest="transaction_id", help="거래 ID")

    export_parser = subparsers.add_parser("export", help="CSV 내보내기")
    export_parser.add_argument("--out", required=True, help="출력 CSV 파일 경로")
    export_parser.add_argument("--month", help="대상 월 (YYYY-MM)")
    export_parser.add_argument("--from", dest="date_from", help="시작 날짜 (YYYY-MM-DD)")
    export_parser.add_argument("--to", dest="date_to", help="종료 날짜 (YYYY-MM-DD)")

    import_parser = subparsers.add_parser("import", help="CSV 가져오기")
    import_parser.add_argument("--from", dest="csv_path", required=True, help="입력 CSV 파일 경로")

    return parser


def _input_with_retry(prompt: str, validator, *args):
    while True:
        raw_value = input(prompt).strip()
        try:
            return validator(raw_value, *args) if args else validator(raw_value)
        except ValueError as exc:
            print(f"[ERROR] {exc}")


def _input_optional(prompt: str) -> str:
    return input(prompt).strip()


def cmd_add(service: BudgetService) -> None:
    categories = service.get_category_names()
    if not categories:
        raise ValueError(
            "등록된 카테고리가 없습니다. 먼저 'category add <이름>' 명령으로 카테고리를 추가하세요."
        )

    print("=== 거래 추가 ===")
    print(f"사용 가능한 카테고리: {', '.join(categories)}")

    date = _input_with_retry("날짜 (YYYY-MM-DD): ", validate_date)
    txn_type = _input_with_retry("타입 (income/expense): ", validate_type)
    category = _input_with_retry("카테고리: ", validate_category, categories)
    amount = _input_with_retry("금액 (양수 정수): ", validate_amount)
    memo = _input_optional("메모 (선택): ")
    tags_raw = _input_optional("태그 (쉼표 구분, 선택): ")

    transaction = service.add_transaction(
        date=date,
        txn_type=txn_type,
        category=category,
        amount=amount,
        memo=memo,
        tags=parse_tags(tags_raw),
    )
    print(f"[성공] 거래가 저장되었습니다. ID: {transaction.id}")


def print_transactions(title: str, transactions) -> None:
    print(title)
    print_transaction_header()
    count = 0
    for transaction in transactions:
        print(format_transaction_row(transaction))
        count += 1
    print("-" * 90)
    if count == 0:
        print("[INFO] 출력할 거래가 없습니다.")
    else:
        print(f"총 {count}건")


def cmd_summary(service: BudgetService, month: str, top_n: int) -> None:
    result = service.summary(month, top_n)
    print(f"=== {month} 월별 요약 ===")

    if result["count"] == 0:
        print("[INFO] 해당 월의 거래 데이터가 없습니다.")
        return

    print(f"총 거래 수 : {result['count']}건")
    print(f"총 수입    : {result['total_income']:>12,}원")
    print(f"총 지출    : {result['total_expense']:>12,}원")
    print(f"잔액       : {result['balance']:>12,}원")

    budget = result["budget"]
    if budget:
        print()
        print(f"예산       : {budget['amount']:>12,}원")
        print(f"사용률     : {budget['usage_rate']:>11.1f}%")
        if budget["exceeded"]:
            print(f"[경고] 예산을 {abs(budget['remaining']):,}원 초과했습니다.")
        else:
            print(f"남은 예산  : {budget['remaining']:>12,}원")

    if result["top_categories"]:
        print()
        print(f"카테고리별 지출 TOP {top_n}")
        for rank, (category, amount) in enumerate(result["top_categories"], start=1):
            print(f"{rank}. {category}: {amount:,}원")


@handle_errors
def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    service = BudgetService(Path(args.data_dir))

    if args.command == "add":
        cmd_add(service)
    elif args.command == "list":
        print_transactions(
            f"=== 최신순 거래 목록 (최대 {args.limit}건) ===",
            service.list_transactions(args.limit),
        )
    elif args.command == "search":
        print_transactions(
            "=== 거래 검색 결과 ===",
            service.search_transactions(
                date_from=args.date_from,
                date_to=args.date_to,
                category=args.category,
                txn_type=args.txn_type,
                keyword=args.keyword,
                tag=args.tag,
            ),
        )
    elif args.command == "summary":
        cmd_summary(service, args.month, args.top)
    elif args.command == "budget":
        if args.budget_action == "set":
            budget = service.set_budget(args.month, args.amount)
            print(f"[성공] {budget.month} 예산을 {budget.amount:,}원으로 설정했습니다.")
        elif args.budget_action == "get":
            budget = service.get_budget(args.month)
            if budget:
                print(f"{budget.month} 예산: {budget.amount:,}원")
            else:
                print(f"[INFO] {args.month} 예산이 설정되어 있지 않습니다.")
    elif args.command == "category":
        if args.category_action == "list":
            categories = service.list_categories()
            if not categories:
                print("[INFO] 등록된 카테고리가 없습니다.")
            else:
                print("=== 카테고리 목록 ===")
                for index, category in enumerate(categories, start=1):
                    print(f"{index}. {category}")
        elif args.category_action == "add":
            category = service.add_category(args.name)
            print(f"[성공] 카테고리 '{category}'을(를) 추가했습니다.")
        elif args.category_action == "remove":
            service.remove_category(args.name)
            print(f"[성공] 카테고리 '{args.name}'을(를) 삭제했습니다.")
    elif args.command == "update":
        transaction = service.update_transaction(
            args.transaction_id,
            date=args.date,
            type=args.txn_type,
            category=args.category,
            amount=args.amount,
            memo=args.memo,
            tags=args.tags,
        )
        print(f"[성공] 거래 {transaction.id}을(를) 수정했습니다.")
        print_transaction_header()
        print(format_transaction_row(transaction))
    elif args.command == "delete":
        service.delete_transaction(args.transaction_id)
        print(f"[성공] 거래 {args.transaction_id}을(를) 삭제했습니다.")
    elif args.command == "export":
        count = service.export_csv(
            out_path=args.out,
            month=args.month,
            date_from=args.date_from,
            date_to=args.date_to,
        )
        print(f"[성공] {count}건의 거래를 '{args.out}' 파일로 내보냈습니다.")
    elif args.command == "import":
        count = service.import_csv(args.csv_path)
        print(f"[성공] {count}건의 거래를 가져왔습니다.")

    return 0

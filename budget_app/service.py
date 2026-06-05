"""Business logic for transactions, categories, budgets, and CSV I/O."""

from __future__ import annotations

import csv
import heapq
from collections import defaultdict
from pathlib import Path
from typing import Any, Generator, List, Optional

from budget_app.decorators import log_execution
from budget_app.models import Budget, Category, Transaction
from budget_app.repository import BudgetRepository, CategoryRepository, TransactionRepository
from budget_app.validators import (
    parse_tags,
    validate_amount,
    validate_category,
    validate_date,
    validate_month,
    validate_type,
)


class BudgetService:
    """Application service layer for the budget CLI."""

    def __init__(self, data_dir: Path) -> None:
        self._transaction_repo = TransactionRepository(data_dir)
        self._category_repo = CategoryRepository(data_dir)
        self._budget_repo = BudgetRepository(data_dir)

    def get_category_names(self) -> List[str]:
        return self._category_repo.list_names()

    def add_category(self, name: str) -> str:
        name = name.strip()
        if not name:
            raise ValueError("카테고리 이름은 비워둘 수 없습니다.")

        if name in self._category_repo.list_names():
            raise ValueError(f"이미 존재하는 카테고리입니다: {name}")

        self._category_repo.add(Category(name=name))
        return name

    def list_categories(self) -> List[str]:
        return self._category_repo.list_names()

    def remove_category(self, name: str) -> None:
        name = name.strip()
        categories = self._category_repo.list_names()
        if name not in categories:
            raise ValueError(f"존재하지 않는 카테고리입니다: {name}")

        for transaction in self._transaction_repo.iter_all():
            if transaction.category == name:
                raise ValueError(
                    f"카테고리 '{name}'을 사용하는 거래가 있어 삭제할 수 없습니다. "
                    "먼저 해당 거래를 수정하거나 삭제하세요."
                )

        self._category_repo.remove(name)

    @log_execution
    def add_transaction(
        self,
        date: str,
        txn_type: str,
        category: str,
        amount: int,
        memo: str = "",
        tags: Optional[List[str]] = None,
    ) -> Transaction:
        date = validate_date(date)
        txn_type = validate_type(txn_type)
        validate_category(category, self._category_repo.list_names())
        if amount <= 0:
            raise ValueError("금액은 0보다 커야 합니다.")

        transaction = Transaction(
            id=Transaction.generate_id(),
            type=txn_type,
            date=date,
            amount=amount,
            category=category,
            memo=memo,
            tags=tags or [],
        )
        self._transaction_repo.add(transaction)
        return transaction

    def list_transactions(self, limit: int = 20) -> Generator[Transaction, None, None]:
        if limit <= 0:
            raise ValueError("--limit은 1 이상의 정수여야 합니다.")

        latest = heapq.nlargest(
            limit,
            self._transaction_repo.iter_all(),
            key=lambda transaction: (transaction.date, transaction.id),
        )
        for transaction in latest:
            yield transaction

    def search_transactions(
        self,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        category: Optional[str] = None,
        txn_type: Optional[str] = None,
        keyword: Optional[str] = None,
        tag: Optional[str] = None,
    ) -> Generator[Transaction, None, None]:
        if date_from:
            validate_date(date_from)
        if date_to:
            validate_date(date_to)
        if date_from and date_to and date_from > date_to:
            raise ValueError("--from 날짜는 --to 날짜보다 늦을 수 없습니다.")
        if txn_type:
            txn_type = validate_type(txn_type)
        if category:
            validate_category(category, self._category_repo.list_names())

        matches: List[Transaction] = []
        for transaction in self._transaction_repo.iter_all():
            if date_from and transaction.date < date_from:
                continue
            if date_to and transaction.date > date_to:
                continue
            if category and transaction.category != category:
                continue
            if txn_type and transaction.type != txn_type:
                continue
            if keyword and keyword.lower() not in transaction.memo.lower():
                continue
            if tag and tag not in transaction.tags:
                continue
            matches.append(transaction)

        matches.sort(key=lambda transaction: (transaction.date, transaction.id), reverse=True)
        for transaction in matches:
            yield transaction

    @log_execution
    def update_transaction(self, transaction_id: str, **kwargs: Any) -> Transaction:
        if self._transaction_repo.find_by_id(transaction_id) is None:
            raise ValueError(f"존재하지 않는 거래 ID입니다: {transaction_id}")

        updates: dict[str, Any] = {}
        if kwargs.get("date"):
            updates["date"] = validate_date(kwargs["date"])
        if kwargs.get("type"):
            updates["type"] = validate_type(kwargs["type"])
        if kwargs.get("category"):
            updates["category"] = validate_category(
                kwargs["category"],
                self._category_repo.list_names(),
            )
        if kwargs.get("amount") is not None:
            amount = int(kwargs["amount"])
            if amount <= 0:
                raise ValueError("금액은 0보다 커야 합니다.")
            updates["amount"] = amount
        if kwargs.get("memo") is not None:
            updates["memo"] = kwargs["memo"]
        if kwargs.get("tags") is not None:
            updates["tags"] = parse_tags(kwargs["tags"])

        if not updates:
            raise ValueError(
                "수정할 항목이 없습니다. --date, --type, --category, --amount, "
                "--memo, --tags 중 하나 이상을 입력하세요."
            )

        self._transaction_repo.update(transaction_id, updates)
        updated = self._transaction_repo.find_by_id(transaction_id)
        if updated is None:
            raise ValueError(f"거래 수정 후 데이터를 찾을 수 없습니다: {transaction_id}")
        return updated

    @log_execution
    def delete_transaction(self, transaction_id: str) -> None:
        if not self._transaction_repo.delete(transaction_id):
            raise ValueError(f"존재하지 않는 거래 ID입니다: {transaction_id}")

    @log_execution
    def summary(self, month: str, top_n: int = 5) -> dict[str, Any]:
        validate_month(month)
        if top_n <= 0:
            raise ValueError("--top은 1 이상의 정수여야 합니다.")

        total_income = 0
        total_expense = 0
        count = 0
        category_expenses: dict[str, int] = defaultdict(int)

        for transaction in self._transaction_repo.iter_all():
            if not transaction.date.startswith(month):
                continue

            count += 1
            if transaction.type == "income":
                total_income += transaction.amount
            else:
                total_expense += transaction.amount
                category_expenses[transaction.category] += transaction.amount

        top_categories = sorted(
            category_expenses.items(),
            key=lambda item: item[1],
            reverse=True,
        )[:top_n]

        budget = self._budget_repo.find_by_month(month)
        budget_info = None
        if budget:
            usage_rate = (total_expense / budget.amount * 100) if budget.amount else 0
            budget_info = {
                "amount": budget.amount,
                "usage_rate": round(usage_rate, 1),
                "exceeded": total_expense > budget.amount,
                "remaining": budget.amount - total_expense,
            }

        return {
            "month": month,
            "count": count,
            "total_income": total_income,
            "total_expense": total_expense,
            "balance": total_income - total_expense,
            "top_categories": top_categories,
            "budget": budget_info,
        }

    @log_execution
    def set_budget(self, month: str, amount: int) -> Budget:
        validate_month(month)
        if amount <= 0:
            raise ValueError("예산 금액은 0보다 커야 합니다.")

        budget = Budget(month=month, amount=amount)
        self._budget_repo.set(budget)
        return budget

    def get_budget(self, month: str) -> Optional[Budget]:
        validate_month(month)
        return self._budget_repo.find_by_month(month)

    @log_execution
    def export_csv(
        self,
        out_path: str,
        month: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> int:
        if month:
            validate_month(month)
        if date_from:
            validate_date(date_from)
        if date_to:
            validate_date(date_to)
        if date_from and date_to and date_from > date_to:
            raise ValueError("--from 날짜는 --to 날짜보다 늦을 수 없습니다.")
        if not month and not date_from and not date_to:
            raise ValueError("export는 --month 또는 --from/--to 조건이 필요합니다.")

        count = 0
        with open(out_path, "w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["date", "type", "category", "amount", "memo", "tags"])

            for transaction in self._transaction_repo.iter_all():
                if month and not transaction.date.startswith(month):
                    continue
                if date_from and transaction.date < date_from:
                    continue
                if date_to and transaction.date > date_to:
                    continue

                writer.writerow(
                    [
                        transaction.date,
                        transaction.type,
                        transaction.category,
                        transaction.amount,
                        transaction.memo,
                        ",".join(transaction.tags),
                    ]
                )
                count += 1

        return count

    @log_execution
    def import_csv(self, csv_path: str) -> int:
        path = Path(csv_path)
        if not path.exists():
            raise FileNotFoundError(f"CSV 파일을 찾을 수 없습니다: {csv_path}")

        categories = self._category_repo.list_names()
        count = 0
        errors: List[str] = []

        with open(path, "r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            required = {"date", "type", "category", "amount"}
            missing = required.difference(reader.fieldnames or [])
            if missing:
                raise ValueError(f"CSV 필수 컬럼이 없습니다: {', '.join(sorted(missing))}")

            for line_number, row in enumerate(reader, start=2):
                try:
                    date = validate_date(row["date"].strip())
                    txn_type = validate_type(row["type"].strip())
                    category = validate_category(row["category"].strip(), categories)
                    amount = validate_amount(row["amount"].strip())
                    memo = row.get("memo", "").strip()
                    tags = parse_tags(row.get("tags", "").strip())

                    self._transaction_repo.add(
                        Transaction(
                            id=Transaction.generate_id(),
                            type=txn_type,
                            date=date,
                            amount=amount,
                            category=category,
                            memo=memo,
                            tags=tags,
                        )
                    )
                    count += 1
                except (KeyError, ValueError) as exc:
                    errors.append(f"{line_number}행: {exc}")

        if errors:
            print(f"[WARN] {len(errors)}건은 가져오지 못했습니다.")
            for error in errors:
                print(f"  - {error}")

        return count

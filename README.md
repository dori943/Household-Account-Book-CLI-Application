# Household Account Book CLI Application

Python 표준 라이브러리만으로 동작하는 가계부 CLI 애플리케이션입니다. 터미널에서 수입과 지출을 기록하고, 거래 내역 조회, 조건 검색, 월별 요약, 예산 설정, 카테고리 관리, CSV 가져오기/내보내기를 할 수 있습니다.

## 주요 기능

- 거래 추가, 조회, 검색, 수정, 삭제
- 월별 수입/지출/잔액 요약
- 월별 예산 설정 및 조회
- 카테고리 추가, 목록 조회, 삭제
- CSV 파일 export/import
- JSONL 파일 기반 데이터 저장
- `argparse` 기반 CLI 명령 처리

## 프로젝트 구조

```text
budget_app/
├── __init__.py
├── __main__.py
├── cli.py          # CLI 명령 파서와 명령 핸들러
├── decorators.py   # 예외 처리 및 실행 로그 데코레이터
├── models.py       # Transaction, Category, Budget 모델
├── repository.py   # JSONL 파일 입출력 저장소 계층
├── service.py      # 거래/예산/카테고리 비즈니스 로직
├── utils.py        # 출력 포맷 유틸리티
└── validators.py   # 날짜, 금액, 유형, 카테고리 검증

data/
├── transactions.jsonl
├── categories.jsonl
└── budgets.jsonl
```

## 실행 환경

- Python 3.10 이상
- 외부 라이브러리 없음

## 실행 방법

```bash
python -m budget_app --help
```

데이터 저장 위치를 바꾸고 싶다면 `--data-dir` 옵션을 사용합니다.

```bash
python -m budget_app --data-dir ./data list
```

## 명령어 요약

| 명령어 | 설명 | 예시 |
| --- | --- | --- |
| `add` | 거래 추가 | `python -m budget_app add` |
| `list` | 최근 거래 목록 조회 | `python -m budget_app list --limit 20` |
| `search` | 조건별 거래 검색 | `python -m budget_app search --from 2025-01-01 --to 2025-01-31` |
| `summary` | 월별 요약 조회 | `python -m budget_app summary --month 2025-01 --top 5` |
| `budget set` | 월별 예산 설정 | `python -m budget_app budget set --month 2025-01 --amount 300000` |
| `budget get` | 월별 예산 조회 | `python -m budget_app budget get --month 2025-01` |
| `category list` | 카테고리 목록 조회 | `python -m budget_app category list` |
| `category add` | 카테고리 추가 | `python -m budget_app category add 식비` |
| `category remove` | 카테고리 삭제 | `python -m budget_app category remove 식비` |
| `update` | 거래 수정 | `python -m budget_app update --id a1b2c3d4 --amount 15000` |
| `delete` | 거래 삭제 | `python -m budget_app delete --id a1b2c3d4` |
| `export` | CSV 내보내기 | `python -m budget_app export --out january.csv --month 2025-01` |
| `import` | CSV 가져오기 | `python -m budget_app import --from backup.csv` |

## 사용 예시

### 1. 카테고리 추가

```bash
python -m budget_app category add 식비
python -m budget_app category add 교통비
python -m budget_app category list
```

### 2. 예산 설정

```bash
python -m budget_app budget set --month 2025-01 --amount 300000
python -m budget_app budget get --month 2025-01
```

### 3. 거래 추가

`add` 명령은 대화형 입력 방식으로 동작합니다.

```bash
python -m budget_app add
```

입력 항목은 다음과 같습니다.

- 날짜: `YYYY-MM-DD`
- 유형: `income` 또는 `expense`
- 카테고리: 등록된 카테고리명
- 금액: 0보다 큰 정수
- 메모: 선택 입력
- 태그: 쉼표로 구분한 선택 입력

### 4. 거래 목록 조회

```bash
python -m budget_app list --limit 10
```

### 5. 거래 검색

```bash
python -m budget_app search --from 2025-01-01 --to 2025-01-31
python -m budget_app search --category 식비
python -m budget_app search --type expense
python -m budget_app search --q 점심
python -m budget_app search --tag 고정지출
```

### 6. 월별 요약 조회

```bash
python -m budget_app summary --month 2025-01 --top 3
```

### 7. 거래 수정

```bash
python -m budget_app update --id a1b2c3d4 --amount 15000 --memo "점심 식사"
python -m budget_app update --id a1b2c3d4 --category 식비 --tags "식사,외식"
```

### 8. 거래 삭제

```bash
python -m budget_app delete --id a1b2c3d4
```

### 9. CSV 내보내기

```bash
python -m budget_app export --out january.csv --month 2025-01
python -m budget_app export --out range.csv --from 2025-01-01 --to 2025-03-31
```

### 10. CSV 가져오기

```bash
python -m budget_app import --from backup.csv
```

## 데이터 저장 형식

데이터는 JSON Lines 형식으로 저장됩니다. 한 줄에 하나의 JSON 객체가 기록되어, 큰 파일도 줄 단위로 읽고 처리할 수 있습니다.

### 거래 데이터 예시

```jsonl
{"id":"a1b2c3d4","type":"expense","date":"2025-01-15","amount":12000,"category":"식비","memo":"점심","tags":["식사","외식"]}
{"id":"e5f6g7h8","type":"income","date":"2025-01-25","amount":3000000,"category":"급여","memo":"1월 급여","tags":[]}
```

### CSV 형식

`export` 명령으로 생성되는 CSV 파일은 다음 컬럼을 사용합니다.

| 컬럼 | 설명 | 예시 |
| --- | --- | --- |
| `date` | 거래 날짜 | `2025-01-15` |
| `type` | 거래 유형 | `income`, `expense` |
| `category` | 카테고리 | `식비` |
| `amount` | 금액 | `12000` |
| `memo` | 메모 | `점심` |
| `tags` | 쉼표로 구분한 태그 | `식사,외식` |

```csv
date,type,category,amount,memo,tags
2025-01-15,expense,식비,12000,점심,"식사,외식"
2025-01-25,income,급여,3000000,1월 급여,
```

## 계층별 책임

| 계층 | 파일 | 책임 |
| --- | --- | --- |
| CLI | `cli.py`, `__main__.py` | 명령어 파싱, 사용자 입출력 |
| 검증 | `validators.py` | 날짜, 월, 금액, 유형, 카테고리 검증 |
| 서비스 | `service.py` | 거래 CRUD, 검색, 요약, 예산, CSV 처리 |
| 저장소 | `repository.py` | JSONL 파일 읽기, 추가, 수정, 삭제 |
| 모델 | `models.py` | 도메인 데이터 객체 |
| 공통 | `decorators.py`, `utils.py` | 예외 처리, 실행 로그, 출력 포맷 |

[ CLI 계층 ] ───> [ 서비스 계층 ] ───> [ 저장소 계층 ] ───> [ 모델 계층 ]
(화면/입출력)       (비즈니스 로직)       (데이터 입출력)       (데이터 구조)

여기서 모델의 책임은 데이터의 구조를 정의함. 순수한 데이터 객체 (예: Transaction 클래스에 일자, 금액 등의 필드 정의). 즉, 다른 계층에 의존하지 않는 영역임.

저장소의 책임은 데이터의 저장과 조회를 전담함.

서비스는 프로그램의 '비즈니스 로직'을 처리함. 저장소와 모델을 조합해서 가계부의 기능을 수행하며, 지출을 추가할 때 현재 잔액보다 많으면 경고를 보낸다와 같은 규칙이 서비스 계층에 들어감.

CLI는 사용자와의 입출력을 전담함. argparse코드나 print등이 여기에 해당하며, 사용자에게 인자를 받아 서비스에 넘겨주고, 서비스 계층이 돌려준 결과를 출력하는 역할을 함.

### yield 기반 제너레이터와 스트리밍 처리 (Memory)
기존 방식 (List 리턴) : open().readlines() 등으로 파일의 모든 테이터를 메모리에 한번에 올린 뒤 처리함. 
제너레이터 방식 (yield): 데이터를 한 줄씩 읽어서 처리하고 바로 버림. 메모리에는 언제나 단 한 줄의 데이터만 올라감.

### 타입 힌트를 통한 입출력 계약의 이점
파이썬은 동적 타이핑 언어로, 각 함수마다 어떤 타입을 써야하는지 정하는 것이 유지보수 관리 측면에서도 편함.

1. 실수 방지
2. 개발 속도 향상(자동완성) : IDE가 txn이 transaction객체라는 것을 알기에 txn.뒤에 올 수 있는 필드를 알아서 추천해줌.

아래는 typing의 List로 타입 힌트 계약을 명확히 한 코드임.
```bash
from typing import List
from .models import Transaction

def calculate_total(transactions: List[Transaction]) -> int:
    total: int = 0
    for txn in transactions:
        total += txn.amount # 정적 분석기와 IDE가 txn.amount가 '숫자'임을 알고 자동완성해 줌
    return total
```

## 종료 코드

| 코드 | 의미 |
| --- | --- |
| `0` | 정상 종료 |
| `1` | 사용자 입력 또는 비즈니스 규칙 오류 |
| `2` | 예상하지 못한 오류 |

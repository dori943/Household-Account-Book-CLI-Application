"""JSONL-backed repositories for the budget CLI."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Generator, List, Optional

from budget_app.models import Budget, Category, Transaction


class BaseRepository:
    """Common JSON Lines file operations."""

    def __init__(self, filepath: Path) -> None:
        self._filepath = filepath
        self._ensure_file()

    @property
    def filepath(self) -> Path:
        return self._filepath

    def _ensure_file(self) -> None:
        self._filepath.parent.mkdir(parents=True, exist_ok=True)
        if not self._filepath.exists():
            self._filepath.touch()

    def _iter_rows(self) -> Generator[dict[str, Any], None, None]:
        with open(self._filepath, "r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                if line:
                    yield json.loads(line)

    def _append(self, record: dict[str, Any]) -> None:
        with open(self._filepath, "a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    def _read_all(self) -> List[dict[str, Any]]:
        return list(self._iter_rows())

    def _rewrite(self, records: List[dict[str, Any]]) -> None:
        directory = self._filepath.parent
        fd, temp_path = tempfile.mkstemp(dir=str(directory), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as temp_file:
                for record in records:
                    temp_file.write(json.dumps(record, ensure_ascii=False) + "\n")
            os.replace(temp_path, self._filepath)
        except Exception:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise


class TransactionRepository(BaseRepository):
    """Repository for transaction records."""

    def __init__(self, data_dir: Path) -> None:
        super().__init__(data_dir / "transactions.jsonl")

    def add(self, transaction: Transaction) -> None:
        self._append(transaction.to_dict())

    def iter_all(self) -> Generator[Transaction, None, None]:
        for row in self._iter_rows():
            yield Transaction.from_dict(row)

    def find_by_id(self, transaction_id: str) -> Optional[Transaction]:
        for transaction in self.iter_all():
            if transaction.id == transaction_id:
                return transaction
        return None

    def update(self, transaction_id: str, updates: dict[str, Any]) -> bool:
        records = self._read_all()
        found = False

        for record in records:
            if record.get("id") == transaction_id:
                record.update(updates)
                found = True
                break

        if found:
            self._rewrite(records)
        return found

    def delete(self, transaction_id: str) -> bool:
        records = self._read_all()
        remaining = [record for record in records if record.get("id") != transaction_id]
        if len(remaining) == len(records):
            return False
        self._rewrite(remaining)
        return True


class CategoryRepository(BaseRepository):
    """Repository for category records."""

    def __init__(self, data_dir: Path) -> None:
        super().__init__(data_dir / "categories.jsonl")

    def add(self, category: Category) -> None:
        self._append(category.to_dict())

    def iter_all(self) -> Generator[Category, None, None]:
        for row in self._iter_rows():
            yield Category.from_dict(row)

    def list_names(self) -> List[str]:
        return [category.name for category in self.iter_all()]

    def remove(self, name: str) -> bool:
        records = self._read_all()
        remaining = [record for record in records if record.get("name") != name]
        if len(remaining) == len(records):
            return False
        self._rewrite(remaining)
        return True


class BudgetRepository(BaseRepository):
    """Repository for monthly budget records."""

    def __init__(self, data_dir: Path) -> None:
        super().__init__(data_dir / "budgets.jsonl")

    def find_by_month(self, month: str) -> Optional[Budget]:
        for row in self._iter_rows():
            if row.get("month") == month:
                return Budget.from_dict(row)
        return None

    def set(self, budget: Budget) -> None:
        records = self._read_all()
        replaced = False

        for record in records:
            if record.get("month") == budget.month:
                record.update(budget.to_dict())
                replaced = True
                break

        if not replaced:
            records.append(budget.to_dict())

        self._rewrite(records)

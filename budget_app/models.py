"""데이터 모델 정의 - dataclass 기반."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from typing import List, Optional


@dataclass
class Transaction:
    """거래 내역 모델."""

    id: str
    type: str                    # "income" | "expense"
    date: str                    # "YYYY-MM-DD"
    amount: int                  # 양수 정수
    category: str
    memo: str = ""
    tags: List[str] = field(default_factory=list)

    # ------------------------------------------------------------------
    # 직렬화 / 역직렬화
    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """JSONL 저장용 dict 변환."""
        data = asdict(self)
        data["tags"] = ",".join(self.tags) if self.tags else ""
        return data

    @classmethod
    def from_dict(cls, data: dict) -> Transaction:
        """dict → Transaction 복원."""
        tags_raw = data.get("tags", "")
        if isinstance(tags_raw, str):
            tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
        else:
            tags = list(tags_raw)
        return cls(
            id=data["id"],
            type=data["type"],
            date=data["date"],
            amount=int(data["amount"]),
            category=data["category"],
            memo=data.get("memo", ""),
            tags=tags,
        )

    @staticmethod
    def generate_id() -> str:
        """UUID 기반 고유 id 생성."""
        return uuid.uuid4().hex[:8]


@dataclass
class Category:
    """카테고리 모델."""

    name: str

    def to_dict(self) -> dict:
        return {"name": self.name}

    @classmethod
    def from_dict(cls, data: dict) -> Category:
        return cls(name=data["name"])


@dataclass
class Budget:
    """월별 예산 모델."""

    month: str   # "YYYY-MM"
    amount: int  # 양수 정수

    def to_dict(self) -> dict:
        return {"month": self.month, "amount": self.amount}

    @classmethod
    def from_dict(cls, data: dict) -> Budget:
        return cls(month=data["month"], amount=int(data["amount"]))
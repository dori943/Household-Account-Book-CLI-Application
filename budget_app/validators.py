"""Input validation helpers."""

from __future__ import annotations

import re
from datetime import datetime
from typing import List


VALID_TYPES = ("income", "expense")


def validate_date(value: str) -> str:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"날짜 형식이 올바르지 않습니다: {value} (YYYY-MM-DD)") from exc
    return value


def validate_month(value: str) -> str:
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", value):
        raise ValueError(f"월 형식이 올바르지 않습니다: {value} (YYYY-MM)")
    return value


def validate_type(value: str) -> str:
    normalized = value.strip().lower()
    if normalized not in VALID_TYPES:
        raise ValueError("타입은 income 또는 expense 중 하나여야 합니다.")
    return normalized


def validate_amount(value: str) -> int:
    try:
        amount = int(value)
    except ValueError as exc:
        raise ValueError(f"금액은 양수 정수여야 합니다: {value}") from exc

    if amount <= 0:
        raise ValueError("금액은 0보다 커야 합니다.")
    return amount


def validate_category(value: str, allowed: List[str]) -> str:
    category = value.strip()
    if not category:
        raise ValueError("카테고리는 비워둘 수 없습니다.")
    if category not in allowed:
        available = ", ".join(allowed) if allowed else "없음"
        raise ValueError(
            f"등록되지 않은 카테고리입니다: {category}. "
            f"사용 가능: {available}. 먼저 category add 명령으로 등록하세요."
        )
    return category


def parse_tags(value: str) -> List[str]:
    return [tag.strip() for tag in value.split(",") if tag.strip()]

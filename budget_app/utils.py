"""Formatting helpers for CLI output."""

from __future__ import annotations

from budget_app.models import Transaction


def print_transaction_header() -> None:
    print("-" * 90)
    print(
        f"{'ID':<10} {'날짜':<12} {'타입':<8} "
        f"{'카테고리':<14} {'금액':>12} {'메모':<20} 태그"
    )
    print("-" * 90)


def format_transaction_row(transaction: Transaction) -> str:
    tags = ",".join(transaction.tags) if transaction.tags else "-"
    memo = transaction.memo if transaction.memo else "-"
    return (
        f"{transaction.id:<10} {transaction.date:<12} {transaction.type:<8} "
        f"{transaction.category:<14} {transaction.amount:>12,} "
        f"{memo:<20} {tags}"
    )

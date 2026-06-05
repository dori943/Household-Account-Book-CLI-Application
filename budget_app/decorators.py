"""Decorators for logging and top-level error handling."""

from __future__ import annotations

import functools
import sys
import time
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


def log_execution(func: F) -> F:
    """Print a compact execution-time log for service operations."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            print(f"[LOG] {func.__qualname__} completed in {elapsed:.4f}s")

    return wrapper  # type: ignore[return-value]


def handle_errors(func: F) -> F:
    """Convert exceptions into user-facing messages and non-zero exit codes."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except SystemExit:
            raise
        except KeyboardInterrupt:
            print("\n[INFO] 사용자 요청으로 중단했습니다.")
            return 130
        except FileNotFoundError as exc:
            print(f"[ERROR] 파일을 찾을 수 없습니다: {exc}")
            print("[HINT] 경로를 확인하거나 --data-dir 옵션을 확인하세요.")
            return 1
        except ValueError as exc:
            print(f"[ERROR] {exc}")
            print("[HINT] 사용 방법은 --help로 확인할 수 있습니다.")
            return 1
        except Exception as exc:
            print(f"[ERROR] 예상하지 못한 오류가 발생했습니다: {exc}")
            print("[HINT] data 폴더의 JSONL 파일 형식을 확인하세요.")
            return 2

    return wrapper  # type: ignore[return-value]

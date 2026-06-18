import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


RETRYABLE_MARKERS = ("429", "503", "timeout", "timed out", "temporarily unavailable", "rate limit")


def with_retry(operation: Callable[[], T], attempts: int = 3, base_delay: float = 1.0) -> T:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return operation()
        except Exception as exc:
            last_error = exc
            message = str(exc).lower()
            retryable = any(marker in message for marker in RETRYABLE_MARKERS)
            if not retryable or attempt == attempts - 1:
                raise
            time.sleep(base_delay * (2**attempt))
    raise RuntimeError("Retry operation failed") from last_error

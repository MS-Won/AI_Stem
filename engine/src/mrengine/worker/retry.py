"""일시적인 저장소·네트워크 오류를 몇 번 다시 시도한다 (12-10: Supabase 520로 Stem 트랙 하나가 빠짐)."""
from __future__ import annotations

import logging
import time
from typing import Callable, TypeVar

T = TypeVar("T")
log = logging.getLogger(__name__)


def retry(fn: Callable[[], T], tries: int = 3, wait_s: float = 2.0, sleep: Callable[[float], None] = time.sleep) -> T:
    """fn을 최대 tries번 부른다. 실패 사이에 wait_s, 2*wait_s, ... 기다린다. 모두 실패하면 마지막 오류를 올린다."""
    for i in range(tries):
        try:
            return fn()
        except Exception:
            if i == tries - 1:
                raise
            log.warning("일시 오류, %d번째 다시 시도", i + 1, exc_info=True)
            sleep(wait_s * (i + 1))
    raise AssertionError("unreachable")

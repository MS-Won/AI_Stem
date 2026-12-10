"""저장소 일시 오류(12-10 Supabase 520로 Stem 트랙 업로드 실패) → 몇 번 다시 시도한다."""
import pytest

from mrengine.worker.retry import retry


def test_retry_succeeds_after_transient_errors():
    calls, waits = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("520")
        return "ok"

    assert retry(flaky, tries=3, wait_s=1.5, sleep=waits.append) == "ok"
    assert len(calls) == 3
    assert waits == [1.5, 3.0]  # 점점 길게 기다림


def test_retry_raises_last_error_when_all_fail():
    def bad():
        raise RuntimeError("520")

    with pytest.raises(RuntimeError):
        retry(bad, tries=3, wait_s=0, sleep=lambda s: None)

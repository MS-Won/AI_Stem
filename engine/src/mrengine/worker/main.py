"""워커 진입점: python -m mrengine.worker.main (engine/run_worker.bat)"""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Callable

from mrengine.worker.process import EngineFn, process_one
from mrengine.worker.store import JobStore

log = logging.getLogger("mrengine.worker")
ENGINE_DIR = Path(__file__).resolve().parents[3]


def cleanup_expired(store: JobStore, limit: int = 100) -> int:
    done = 0
    for job in store.expired(limit):
        try:
            store.delete_files(job)
            store.mark_files_deleted(job.id)
            done += 1
        except Exception:
            log.exception("만료 파일 삭제 실패 %s", job.id)
    return done


def run_loop(
    store: JobStore,
    engine: EngineFn,
    tmp_root: Path,
    *,
    poll_s: float = 15.0,
    cleanup_every_s: float = 3600.0,
    max_iterations: int | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    n = store.requeue_stale()
    if n:
        log.info("끊긴 작업 %d개를 다시 대기열로", n)
    last_cleanup: float | None = None
    i = 0
    while max_iterations is None or i < max_iterations:
        i += 1
        try:
            store.heartbeat()
            now = time.monotonic()
            if last_cleanup is None or now - last_cleanup >= cleanup_every_s:
                deleted = cleanup_expired(store)
                if deleted:
                    log.info("만료 작업 %d개 파일 삭제", deleted)
                last_cleanup = now
            if process_one(store, engine, tmp_root) is None:
                sleep(poll_s)
        except Exception:  # 네트워크 끊김 등: 잠시 쉬고 다시
            log.exception("대기열 처리 오류, %.0f초 뒤 다시 시도", poll_s)
            sleep(poll_s)


def build_engine(tmp_root: Path) -> EngineFn:
    from mrengine.pipeline import PipelineConfig, run_pipeline
    from mrengine.separate import DEFAULT_MODELS, MODEL_DIR, AudioSeparatorBackend

    separators = [AudioSeparatorBackend(m, MODEL_DIR, tmp_root / "_sep") for m in DEFAULT_MODELS]
    cfg = PipelineConfig(strength=1.0, ensemble_method="avg")
    log.info("모델 로드 완료: %s", ", ".join(DEFAULT_MODELS))

    def run(inp: Path, out: Path) -> dict:
        return run_pipeline(inp, out, separators, cfg)

    return run


def main() -> int:
    from dotenv import load_dotenv

    from mrengine.worker.supabase_store import SupabaseJobStore

    load_dotenv(ENGINE_DIR / ".env")
    tmp_root = Path(os.environ.get("WORKER_TMP", ENGINE_DIR / "out" / "worker"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(tmp_root / "worker.log", encoding="utf-8")],
    )
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        log.error("engine/.env에 SUPABASE_URL과 SUPABASE_SERVICE_ROLE_KEY가 필요합니다.")
        return 1
    store = SupabaseJobStore(url, key)
    engine = build_engine(tmp_root)
    log.info("워커 시작. 대기열을 기다립니다 (Ctrl+C로 종료)")
    try:
        run_loop(store, engine, tmp_root)
    except KeyboardInterrupt:
        log.info("워커 종료")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

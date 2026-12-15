"""MR 키 조절 요청 처리(대표 승인 2026-12-08). MR 작업 루프와 따로 도는 스레드에서 돈다.

키 변환은 CPU 15초 남짓이라, 10분짜리 MR 작업 뒤에 줄 세우지 않고 바로 처리한다.
Beta 동안 무료·무제한. 결제 도입 시 유료 기능 후보.
"""
from __future__ import annotations

import logging
import shutil
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Callable, Protocol

from mrengine.preview import make_preview
from mrengine.keyshift import key_file_name, shift_key, validate_semitones

log = logging.getLogger("mrengine.worker")

SOURCE_EXTS = {".wav", ".flac", ".mp3"}


@dataclass
class KeyRequest:
    id: int
    job_id: str
    user_id: str
    semitones: int
    source_path: str | None  # 저장소 results 버킷 안 복구 MR(WAV → FLAC → MP3)


class KeyStore(Protocol):
    def claim_key_request(self) -> KeyRequest | None: ...
    def download_result(self, path: str, dest: Path) -> None: ...
    def upload_result(self, path: str, src: Path, content_type: str) -> None: ...
    def complete_key_request(self, req_id: int, output_path: str) -> None: ...
    def fail_key_request(self, req_id: int, error: str) -> None: ...


ShiftFn = Callable[[Path, Path, int], None]


def process_key_one(store: KeyStore, tmp_root: Path, shift: ShiftFn = shift_key,
                    preview: Callable[[Path, Path], None] = make_preview) -> int | None:
    req = store.claim_key_request()
    if req is None:
        return None
    work = Path(tmp_root) / "_key" / str(req.id)  # ASCII 폴더·파일 이름만 쓴다
    try:
        n = validate_semitones(req.semitones)
        if not req.source_path:
            raise ValueError("원본 MR 경로 없음")
        ext = PurePosixPath(req.source_path).suffix.lower()
        if ext not in SOURCE_EXTS:
            raise ValueError(f"원본 확장자: {ext}")
        work.mkdir(parents=True, exist_ok=True)
        src, dst = work / f"src{ext}", work / "out.mp3"
        store.download_result(req.source_path, src)
        log.info("키 변환 시작 %s %+d", req.job_id, n)
        shift(src, dst, n)
        dest = f"{req.user_id}/{req.job_id}/{key_file_name(n)}"
        store.upload_result(dest, dst, "audio/mpeg")
        try:  # 축가 조정 화면 키 미리 듣기용 저음질(12-16). 실패해도 키 변환은 완료
            low = work / "low.mp3"
            preview(dst, low)
            store.upload_result(dest.replace(".mp3", "_preview.mp3"), low, "audio/mpeg")
        except Exception:
            log.warning("키 미리듣기 만들기 실패 %s", req.job_id, exc_info=True)
        store.complete_key_request(req.id, dest)
        log.info("키 변환 완료 %s %+d", req.job_id, n)
    except Exception as e:
        log.warning("키 변환 실패 %s", req.job_id, exc_info=True)
        try:
            store.fail_key_request(req.id, type(e).__name__)
        except Exception:  # 기록 실패: 10분 뒤 claim이 시간 초과로 실패 처리한다
            log.warning("키 변환 실패 기록 실패 %s", req.id, exc_info=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return req.id


def run_key_loop(
    store: KeyStore,
    tmp_root: Path,
    *,
    poll_s: float = 5.0,
    max_iterations: int | None = None,
    sleep: Callable[[float], None] = time.sleep,
    shift: ShiftFn = shift_key,
) -> None:
    i = 0
    while max_iterations is None or i < max_iterations:
        i += 1
        try:
            if process_key_one(store, tmp_root, shift=shift) is None:
                sleep(poll_s)
        except Exception:  # 네트워크 끊김 등
            log.exception("키 변환 대기열 오류, %.0f초 뒤 다시 시도", poll_s)
            sleep(poll_s)

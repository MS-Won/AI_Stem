"""작업 한 건: 가져오기 → 입력 받기 → 엔진 → 결과 올리기 → 완료/실패."""
from __future__ import annotations

import logging
import shutil
from pathlib import Path, PurePosixPath
from typing import Callable

import soundfile as sf

from mrengine.audio_io import AudioDecodeError
from mrengine.worker.store import MAX_UPLOAD_BYTES, JobStore

log = logging.getLogger("mrengine.worker")

EngineFn = Callable[[Path, Path], dict]

MSG_DECODE = "오디오 파일을 읽을 수 없습니다. 다른 파일로 다시 시도해 주세요."
MSG_OTHER = "처리 중 오류가 발생했습니다. 크레딧은 돌려드렸습니다."

# output_paths 키 → (출력 파일 이름, content type)
OUTPUTS: dict[str, tuple[str, str]] = {
    "mr_restored_mp3": ("mr_restored.mp3", "audio/mpeg"),
    "mr_restored_wav": ("mr_restored.wav", "audio/wav"),
    "mr_baseline_mp3": ("mr_baseline.mp3", "audio/mpeg"),
    "report": ("report.json", "application/json"),
}


def _wav_to_flac(wav: Path) -> Path:
    data, sr = sf.read(str(wav), dtype="int16", always_2d=True)
    flac = wav.with_suffix(".flac")
    sf.write(str(flac), data, sr, subtype="PCM_16", format="FLAC")
    return flac


def _upload_outputs(store: JobStore, out: Path, prefix: str) -> dict[str, str]:
    paths: dict[str, str] = {}
    for key, (name, ctype) in OUTPUTS.items():
        src = out / name
        if key == "mr_restored_wav" and src.stat().st_size > MAX_UPLOAD_BYTES:
            src, key, ctype = _wav_to_flac(src), "mr_restored_flac", "audio/flac"
        dest = f"{prefix}/{src.name}"
        store.upload_result(dest, src, ctype)
        paths[key] = dest
    return paths


def process_one(store: JobStore, engine: EngineFn, tmp_root: Path) -> str | None:
    job = store.claim()
    if job is None:
        return None
    work = Path(tmp_root) / job.id  # ASCII(uuid) 폴더. 원래 파일 이름은 쓰지 않는다
    try:
        work.mkdir(parents=True, exist_ok=True)
        inp = work / f"input{PurePosixPath(job.input_path).suffix.lower()}"
        store.download_input(job.input_path, inp)
        log.info("처리 시작 %s (%s)", job.id, job.original_name)
        report = engine(inp, work / "out")
        paths = _upload_outputs(store, work / "out", f"{job.user_id}/{job.id}")
        store.complete(job.id, paths, report)
        log.info("완료 %s", job.id)
    except Exception as e:  # 어떤 실패든 작업을 failed로 돌리고 워커는 계속 돈다
        log.exception("실패 %s", job.id)
        store.fail(job.id, MSG_DECODE if isinstance(e, AudioDecodeError) else MSG_OTHER)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return job.id

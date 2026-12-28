"""작업 한 건: 가져오기 → 입력 받기 → 엔진 → 결과 올리기 → 완료/실패."""
from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path, PurePosixPath
from typing import Callable

import soundfile as sf

from mrengine.preview import make_preview, preview_name

from mrengine.audio_io import AudioDecodeError
from mrengine.pipeline import JobCanceled
from mrengine.worker.store import MAX_UPLOAD_BYTES, JobStore

log = logging.getLogger("mrengine.worker")

EngineFn = Callable[..., dict]  # (입력, 출력 폴더, 취소 여부, tool=작업 종류, crowd=관객 소리 지우기) → report

ALLOWED_EXTS = {".mp3", ".wav", ".flac", ".m4a"}  # web/src/lib/audio-file.ts의 ALLOWED_EXTS와 같게
RETRY_DELAYS_S = (5, 10, 20, 40, 60)  # 완료/실패 기록이 네트워크 오류로 막혔을 때 약 2분 동안 다시 시도

MSG_DECODE = "오디오 파일을 읽을 수 없습니다. 다른 파일로 다시 시도해 주세요."
MSG_OTHER = "처리 중 오류가 발생했습니다. 크레딧은 돌려드렸습니다."

# output_paths 키 → (출력 파일 이름, content type)
OUTPUTS: dict[str, tuple[str, str]] = {
    "mr_restored_mp3": ("mr_restored.mp3", "audio/mpeg"),
    "mr_restored_wav": ("mr_restored.wav", "audio/wav"),
    "mr_baseline_mp3": ("mr_baseline.mp3", "audio/mpeg"),
    "vocals_mp3": ("vocals.mp3", "audio/mpeg"),  # 결과 화면 믹서(보컬/MR)용
    # 축가 조정 화면용 저음질 모노 64kbps 미리듣기(12-16). 만들기 실패해도 작업은 완료한다
    "mr_preview_mp3": ("mr_preview.mp3", "audio/mpeg"),
    "vocals_preview_mp3": ("vocals_preview.mp3", "audio/mpeg"),
    "report": ("report.json", "application/json"),
    # 악기 분리 트랙: 선택 항목. 없거나 저장소가 차거나 업로드가 실패해도 작업은 완료한다(Stem은 덤)
    "drums_mp3": ("drums.mp3", "audio/mpeg"),
    "bass_mp3": ("bass.mp3", "audio/mpeg"),
    "piano_mp3": ("piano.mp3", "audio/mpeg"),  # Stem v2(12-11): 피아노·현악 모델이 있을 때만
    "strings_mp3": ("strings.mp3", "audio/mpeg"),
    "other_mp3": ("other.mp3", "audio/mpeg"),
    # 관객 소리 지우기를 고른 작업만: 지운 박수·환호(결과 믹서에서 S/M으로 다시 들어 보기, 12-14)
    "crowd_mp3": ("crowd.mp3", "audio/mpeg"),
}
OPTIONAL_KEYS = ("crowd_mp3", "mr_preview_mp3", "vocals_preview_mp3")
STEM_KEYS = ("drums_mp3", "bass_mp3", "piano_mp3", "strings_mp3", "other_mp3")
# 피아노·드럼 악보(Ladida Score 1차 12-23, 드럼 12-27): 엔진이 out/score/에 만든 파일 → output_paths 키. 덤이라 실패해도 작업은 완료
SCORE_DIR = "score"
# (보고서 키, 파일 이름 앞부분, 키 앞부분). 피아노 키는 12-23 그대로(score_pdf, score_page_1 …), 드럼은 score_drums_*
SCORE_GROUPS: tuple[tuple[str, str, str], ...] = (("score", "score_piano", "score_"), ("score_drums", "score_drums", "score_drums_"))
SCORE_KINDS: dict[str, tuple[str, str]] = {
    "pdf": ("pdf", "application/pdf"),
    "musicxml": ("musicxml", "application/vnd.recordare.musicxml+xml"),
    "midi": ("mid", "audio/midi"),
    "mp3": ("mp3", "audio/mpeg"),
}
SCORE_FILES: dict[str, tuple[str, str]] = {f"score_{k}": (f"score_piano.{ext}", ct) for k, (ext, ct) in SCORE_KINDS.items()}
STORAGE_LIMIT_BYTES = 1024**3  # Supabase 무료 요금제 전체 저장소
STEM_SKIP_RATIO = 0.7  # 이보다 많이 차 있으면 Stem 업로드만 건너뛴다(대표 결정 2026-12-06)


def _wav_to_flac(wav: Path) -> Path:
    data, sr = sf.read(str(wav), dtype="int16", always_2d=True)
    flac = wav.with_suffix(".flac")
    sf.write(str(flac), data, sr, subtype="PCM_16", format="FLAC")
    return flac


def _retry(fn: Callable[[], None], sleep: Callable[[float], None]) -> None:
    for delay in RETRY_DELAYS_S:
        try:
            return fn()
        except Exception:
            log.warning("기록 실패, %d초 뒤 다시 시도", delay, exc_info=True)
            sleep(delay)
    fn()  # 마지막 시도. 실패하면 예외가 루프로 올라가고 작업은 재시작 때 다시 대기열로 간다


def _storage_full(store: JobStore) -> bool:
    try:
        return store.storage_usage_bytes() > STEM_SKIP_RATIO * STORAGE_LIMIT_BYTES
    except Exception:  # 모르면 올려 본다. 실제로 차 있으면 업로드 실패로 잡힌다
        log.warning("저장소 사용량 확인 실패, Stem 업로드를 시도합니다", exc_info=True)
        return False


def _upload_stems(store: JobStore, out: Path, prefix: str, report: dict, paths: dict[str, str]) -> None:
    present = [k for k in STEM_KEYS if (out / OUTPUTS[k][0]).exists()]
    if not present:
        return
    if _storage_full(store):
        report["stems_skipped"] = "storage"
        return
    try:
        for key in present:
            name, ctype = OUTPUTS[key]
            dest = f"{prefix}/{name}"
            store.upload_result(dest, out / name, ctype)
            paths[key] = dest
    except Exception:  # 일부만 올라간 트랙은 화면에 보이지 않게 뺀다(파일은 만료 때 폴더째 지워짐)
        log.warning("Stem 업로드 실패(작업은 완료)", exc_info=True)
        for key in STEM_KEYS:
            paths.pop(key, None)
        report["stems_skipped"] = "upload_error"


def _score_files(folder: Path, name: str, key: str) -> list[tuple[str, Path, str]]:
    files = [(f"{key}{k}", folder / f"{name}.{ext}", ct) for k, (ext, ct) in SCORE_KINDS.items() if (folder / f"{name}.{ext}").exists()]
    i = 1
    while (page := folder / f"{name}-{i}.png").exists():
        files.append((f"{key}page_{i}", page, "image/png"))
        i += 1
    return files


def _upload_score(store: JobStore, out: Path, prefix: str, report: dict, paths: dict[str, str]) -> None:
    for rkey, name, key in SCORE_GROUPS:
        files = _score_files(out / SCORE_DIR, name, key)
        if not any(k == f"{key}pdf" for k, _p, _c in files):
            continue
        if _storage_full(store):
            report.pop(rkey, None)
            report[f"{rkey}_skipped"] = "storage"
            continue
        try:
            for k, src, ctype in files:
                dest = f"{prefix}/{src.name}"
                store.upload_result(dest, src, ctype)
                paths[k] = dest
        except Exception:  # 일부만 올라간 악보는 화면에 보이지 않게 뺀다(파일은 만료 때 폴더째 지워짐)
            log.warning("악보 업로드 실패(작업은 완료): %s", name, exc_info=True)
            for k, _src, _ct in files:
                paths.pop(k, None)
            report.pop(rkey, None)
            report[f"{rkey}_skipped"] = "upload_error"


def _upload_outputs(store: JobStore, out: Path, prefix: str, report: dict) -> dict[str, str]:
    paths: dict[str, str] = {}
    for key, (name, ctype) in OUTPUTS.items():
        if key in STEM_KEYS:
            continue
        src = out / name
        if key in OPTIONAL_KEYS and not src.exists():
            continue
        if key == "mr_restored_wav" and src.stat().st_size > MAX_UPLOAD_BYTES:
            src, key, ctype = _wav_to_flac(src), "mr_restored_flac", "audio/flac"
            if src.stat().st_size > MAX_UPLOAD_BYTES:  # 아주 긴 곡: 무손실은 빼고 MP3만 준다
                report["lossless_omitted"] = True
                continue
        dest = f"{prefix}/{src.name}"
        store.upload_result(dest, src, ctype)
        paths[key] = dest
    _upload_stems(store, out, prefix, report, paths)
    _upload_score(store, out, prefix, report, paths)
    return paths


def _make_previews(out: Path) -> None:
    for name in ("mr_restored.mp3", "vocals.mp3"):
        src = out / name
        if not src.exists():
            continue
        dst = out / preview_name(name)
        try:
            make_preview(src, dst)
        except Exception:
            log.warning("미리듣기 만들기 실패 %s", name, exc_info=True)
            dst.unlink(missing_ok=True)


def _canceled(store: JobStore, job_id: str) -> bool:
    try:
        return store.is_canceled(job_id)
    except Exception:  # 확인 실패는 '취소 아님'으로 보고 계속한다
        log.warning("취소 확인 실패 %s", job_id, exc_info=True)
        return False


def process_one(
    store: JobStore, engine: EngineFn, tmp_root: Path, sleep: Callable[[float], None] = time.sleep
) -> str | None:
    job = store.claim()
    if job is None:
        return None
    work = Path(tmp_root) / job.id  # ASCII(uuid) 폴더. 원래 파일 이름은 쓰지 않는다
    try:
        work.mkdir(parents=True, exist_ok=True)
        ext = PurePosixPath(job.input_path).suffix.lower()
        if ext not in ALLOWED_EXTS:
            raise AudioDecodeError(f"허용하지 않는 확장자: {ext}")
        inp = work / f"input{ext}"
        store.download_input(job.input_path, inp)
        log.info("처리 시작 %s", job.id)  # 원래 파일 이름은 로그에 남기지 않는다(처리방침 24시간 약속)
        report = engine(inp, work / "out", lambda: _canceled(store, job.id), tool=job.tool, crowd=job.crowd,
                        score_kinds=job.score_kinds)
        if _canceled(store, job.id):
            raise JobCanceled()
        _make_previews(work / "out")
        paths = _upload_outputs(store, work / "out", f"{job.user_id}/{job.id}", report)
    except JobCanceled:  # 사용자가 취소함: 결과를 올리지 않고 끝낸다(상태·환불은 cancel_job이 이미 처리)
        log.info("취소됨 %s", job.id)
        shutil.rmtree(work, ignore_errors=True)
        return job.id
    except Exception as e:  # 어떤 실패든 작업을 failed로 돌리고 워커는 계속 돈다
        log.exception("실패 %s", job.id)
        msg = MSG_DECODE if isinstance(e, AudioDecodeError) else MSG_OTHER
        shutil.rmtree(work, ignore_errors=True)
        _retry(lambda: store.fail(job.id, msg), sleep)
        return job.id
    analysis = report.pop("analysis", None)  # 사용자 작업 기록(jobs.report)에는 넣지 않는다
    try:
        _retry(lambda: store.complete(job.id, paths, report), sleep)
        log.info("완료 %s", job.id)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if analysis is not None:
        _save_analysis(store, analysis)
    return job.id


def _save_analysis(store: JobStore, analysis: dict) -> None:
    """분석 수치를 작업 번호 없이 저장한다. 실패해도 작업은 이미 완료다(분석 한 건만 빠짐)."""
    try:
        store.save_analysis(analysis)
    except Exception:
        log.warning("분석 저장 실패(작업은 완료됨)", exc_info=True)

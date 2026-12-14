"""축가 완성본 굽기 요청 처리(대표 결정 2026-12-14). 키 변환처럼 MR 작업 루프와 따로 도는 CPU 스레드.

복구 MR과 보컬 트랙을 받아 `mrengine.wedding.render_package`로 굽고, 작업 파일과 같은 폴더
(results/{uid}/{job}/wedding_*)에 올린다. 24시간 삭제 때 같이 지워진다.
"""
from __future__ import annotations

import logging
import shutil
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Callable, Protocol

from mrengine.wedding import Edit, render_package

log = logging.getLogger("mrengine.worker")

SOURCE_EXTS = {".wav", ".flac", ".mp3"}
MAX_SEGMENTS = 40
CONTENT_TYPES = {".wav": "audio/wav", ".mp3": "audio/mpeg"}


@dataclass
class RenderRequest:
    id: int
    job_id: str
    user_id: str
    edit: dict
    key: int
    guide_db: float
    mr_path: str | None
    vocals_path: str | None


class RenderStore(Protocol):
    def claim_render_request(self) -> RenderRequest | None: ...
    def download_result(self, path: str, dest: Path) -> None: ...
    def upload_result(self, path: str, src: Path, content_type: str) -> None: ...
    def complete_render_request(self, req_id: int, outputs: dict[str, str]) -> None: ...
    def fail_render_request(self, req_id: int, error: str) -> None: ...


RenderFn = Callable[..., dict[str, Path]]


def parse_edit(d: dict) -> Edit:
    """웹이 보낸 편집 목록(JSON)을 Edit으로. 모양이 틀리면 ValueError(범위 검사는 render 쪽)."""
    if not isinstance(d, dict):
        raise ValueError("편집 목록 형식")
    keep_raw = d.get("keep", [])
    if not isinstance(keep_raw, list) or len(keep_raw) > MAX_SEGMENTS:
        raise ValueError("구간 목록 형식")
    keep: list[tuple[float, float]] = []
    for seg in keep_raw:
        if not isinstance(seg, (list, tuple)) or len(seg) != 2:
            raise ValueError("구간 형식")
        keep.append((float(seg[0]), float(seg[1])))
    try:
        return Edit(keep=keep, xfade_s=float(d.get("xfade_s", 0.06)), fade_out_s=float(d.get("fade_out_s", 0.0)),
                    fade_in_s=float(d.get("fade_in_s", 0.0)), tempo_pct=_int(d.get("tempo_pct", 0)))
    except (TypeError, ValueError) as e:
        raise ValueError("숫자 형식") from e


def _int(v: object) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or int(v) != v:
        raise ValueError("빠르기 형식")
    return int(v)


def _ext(path: str | None) -> str:
    if not path:
        raise ValueError("원본 경로 없음")
    ext = PurePosixPath(path).suffix.lower()
    if ext not in SOURCE_EXTS:
        raise ValueError(f"원본 확장자: {ext}")
    return ext


def process_render_one(store: RenderStore, tmp_root: Path, render: RenderFn = render_package) -> int | None:
    req = store.claim_render_request()
    if req is None:
        return None
    work = Path(tmp_root) / "_render" / str(req.id)  # ASCII 폴더·파일 이름만 쓴다
    try:
        edit = parse_edit(req.edit)
        mr_ext, voc_ext = _ext(req.mr_path), _ext(req.vocals_path)
        work.mkdir(parents=True, exist_ok=True)
        mr, vocals = work / f"mr{mr_ext}", work / f"vocals{voc_ext}"
        store.download_result(req.mr_path, mr)
        store.download_result(req.vocals_path, vocals)
        log.info("완성본 굽기 시작 %s 키 %+d", req.job_id, req.key)
        files = render(mr, vocals, work / "out", edit=edit, key=req.key, guide_db=req.guide_db)
        outputs: dict[str, str] = {}
        for kind, path in files.items():
            dest = f"{req.user_id}/{req.job_id}/{path.name}"
            store.upload_result(dest, path, CONTENT_TYPES[path.suffix.lower()])
            outputs[kind] = dest
        store.complete_render_request(req.id, outputs)
        log.info("완성본 굽기 완료 %s", req.job_id)
    except Exception as e:
        log.warning("완성본 굽기 실패 %s", req.job_id, exc_info=True)
        try:
            store.fail_render_request(req.id, type(e).__name__)
        except Exception:  # 기록 실패: 10분 뒤 claim이 시간 초과로 실패 처리한다
            log.warning("완성본 실패 기록 실패 %s", req.id, exc_info=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return req.id


def run_render_loop(
    store: RenderStore,
    tmp_root: Path,
    *,
    poll_s: float = 5.0,
    max_iterations: int | None = None,
    sleep: Callable[[float], None] = time.sleep,
    render: RenderFn = render_package,
) -> None:
    i = 0
    while max_iterations is None or i < max_iterations:
        i += 1
        try:
            if process_render_one(store, tmp_root, render=render) is None:
                sleep(poll_s)
        except Exception:  # 네트워크 끊김 등
            log.exception("완성본 대기열 오류, %.0f초 뒤 다시 시도", poll_s)
            sleep(poll_s)

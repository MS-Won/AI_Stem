"""청음실 시험곡 기준 결과(A) 일괄 처리.

지금 엔진(`mrengine` 기본 모델·CLI 기본값 strength 1.0, avg 앙상블)과 같은 함수를 같은 순서로 불러
곡마다 A(지금 엔진 MR)를 만든다. 반복 채우기 실험(`repetition_fill.py`)이 같은 중간 결과를 재사용한다.

    cd engine && .venv/Scripts/python scripts/listening_batch.py [--only s03] [--skip-residual]

- 곡 목록: listening/songs/**/<원곡>.mp3 (mr_* 제외) + Test AR/14. 낡은 침대를 타고.mp3
  곡 번호(s00~)는 경로 정렬 순서로 정하고 out/listening/index.json 에 적는다(외부 도구엔 ASCII 이름만).
- 분리 결과: out/listening/<id>/stems_cache/<모델>/ (phase0_batch.load_or_separate 재사용)
- 중간 결과: out/listening/<id>/{baseline,vocals,a_restore,a_final}.npy (baseline, vocals, a_restore=복구 직후, a_final=잔여 스캔 후·피크 처리 전), sections.json
- 청취용: out/listening/<id>/A_mr.wav (finalize_pair(baseline, A)와 같은 피크 처리)
- GPU는 Beta 워커와 같이 쓴다: 한 번에 한 곡, 곡 사이에 GPU 캐시를 비운다.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrengine.audio_io import load_audio, write_wav  # noqa: E402
from mrengine.ensemble import ensemble  # noqa: E402
from mrengine.loudness import restore_section_loudness  # noqa: E402
from mrengine.pipeline import finalize_pair  # noqa: E402
from mrengine.residual import scan_and_reduce  # noqa: E402
from mrengine.restore import restore_choir  # noqa: E402
from mrengine.sections import Section, detect_vocal_sections  # noqa: E402
from mrengine.separate import DEFAULT_MODELS, MODEL_DIR, AudioSeparatorBackend  # noqa: E402
from phase0_batch import _free_memory, _save_atomic, load_or_separate  # noqa: E402

OUT = ENGINE / "out" / "listening"
STRENGTH = 1.0  # cli.py 기본값(서비스와 같은 값)
MAX_GAIN_DB = 6.0
RESIDUAL_DB = -30.0


def song_list() -> list[tuple[str, Path]]:
    songs = sorted(
        p for p in (ROOT / "listening" / "songs").rglob("*.mp3") if not p.name.startswith("mr_")
    )
    extra = ROOT / "Test AR" / "14. 낡은 침대를 타고.mp3"
    items = ([extra] if extra.exists() else []) + songs
    return [(f"s{i:02d}", p) for i, p in enumerate(items)]


def write_index(items: list[tuple[str, Path]]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    idx = {sid: str(p.relative_to(ROOT)).replace("\\", "/") for sid, p in items}
    (OUT / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")


def load_state(song_dir: Path) -> tuple[dict[str, np.ndarray], list[Section]]:
    keys = ["baseline", "vocals", "a_restore", "a_final"]
    if (song_dir / "baseline.npy").exists():
        st = {k: np.load(song_dir / f"{k}.npy", mmap_mode="r") for k in keys if (song_dir / f"{k}.npy").exists()}
    else:
        z = np.load(song_dir / "state.npz")
        st = {k: z[k] for k in z.files}
    secs = [Section(**s) for s in json.loads((song_dir / "sections.json").read_text(encoding="utf-8"))]
    return {k: np.asarray(v) for k, v in st.items()}, secs


def residual(mr: np.ndarray, song_dir: Path) -> tuple[np.ndarray, list]:
    """엔진과 같은 잔여 보컬 스캔(첫 모델로 재분리). 모델은 곡마다 올렸다 내린다(워커와 GPU 공유)."""
    sep = AudioSeparatorBackend(DEFAULT_MODELS[0], MODEL_DIR, song_dir / "_work")
    try:
        return scan_and_reduce(mr, sep, RESIDUAL_DB)
    finally:
        del sep
        _free_memory()


def run_song(sid: str, path: Path, skip_residual: bool) -> dict:
    song_dir = OUT / sid
    song_dir.mkdir(parents=True, exist_ok=True)
    t = {}
    t0 = time.perf_counter()
    mix = load_audio(path)
    n = mix.shape[1]
    stems, t["separate"] = load_or_separate(mix, song_dir, DEFAULT_MODELS)
    _free_memory()
    baseline = ensemble([s.instrumental for s in stems], n, "avg")
    vocals = ensemble([s.vocals for s in stems], n, "avg")
    del stems
    sections = detect_vocal_sections(vocals, mix)
    restored, _ = restore_choir(mix, baseline, vocals, sections, STRENGTH)
    a_pre_loud = restored
    restored, gains = restore_section_loudness(restored, mix, sections, MAX_GAIN_DB)
    t1 = time.perf_counter()
    spans = []
    if not skip_residual:
        restored, spans = residual(restored, song_dir)
    t["residual"] = time.perf_counter() - t1
    for k, v in {"baseline": baseline, "vocals": vocals, "a_restore": a_pre_loud, "a_final": restored}.items():
        _save_atomic(song_dir / f"{k}.npy", v)  # npz(zip)는 CRC 오류가 한 번 났다(12-06 s15). 배열별 .npy로
    (song_dir / "sections.json").write_text(
        json.dumps([s.to_dict() for s in sections], ensure_ascii=False), encoding="utf-8"
    )
    _, a_out = finalize_pair(baseline, restored)
    write_wav(song_dir / "A_mr.wav", a_out)
    t["total"] = time.perf_counter() - t0
    return {"id": sid, "duration_s": n / 44100, "sections": len(sections),
            "choir": sum(s.kind == "choir" for s in sections), "gains_db": gains,
            "residual_spans": len(spans), "timings_s": t}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="쉼표로 구분한 곡 번호(s03,s07)")
    ap.add_argument("--skip-residual", action="store_true")
    args = ap.parse_args(argv)
    items = song_list()
    write_index(items)
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    log = OUT / "batch_log.jsonl"
    for sid, path in items:
        if only and sid not in only:
            continue
        rep = run_song(sid, path, args.skip_residual)
        print(json.dumps(rep, ensure_ascii=False), flush=True)
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps(rep, ensure_ascii=False) + "\n")
        _free_memory()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

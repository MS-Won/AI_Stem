"""같은 곡 샘플로 깎인 악기 되살리기 — 준비 단계 (연구소 2026-12-07~10).

    cd engine
    .venv/Scripts/python scripts/sample_restore_prep.py s02 s07 ...

곡마다 htdemucs(4-stem)를 두 번 돌린다.
  - 원곡 믹스  -> out/research/sample_restore/<sid>/mix_demucs/{drums,bass,other,vocals}.npy
  - 지금 엔진 MR(a_final.npy, 피크 처리 전) -> out/research/sample_restore/<sid>/mr_demucs/...
재료: out/listening/<sid>/ (listening_batch.py 결과: a_final.npy, vocals.npy, sections.json)
운영 모델 파일은 읽기만 한다(no_checksum). engine/src는 바꾸지 않는다.
"""
from __future__ import annotations

import gc
import re
import sys
import time
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))

OUT = ENGINE / "out" / "research" / "sample_restore"
LISTEN = ENGINE / "out" / "listening"
MODEL = "htdemucs.yaml"


def song_path(sid: str) -> Path:
    import json
    idx = json.loads((LISTEN / "index.json").read_text(encoding="utf-8"))
    return ROOT / idx[sid]


def load_mix(sid: str) -> np.ndarray:
    """원곡 믹스(캐시)."""
    from mrengine.audio_io import load_audio
    f = OUT / sid / "mix.npy"
    if f.exists():
        return np.load(f)
    x = load_audio(song_path(sid)).astype(np.float32)
    f.parent.mkdir(parents=True, exist_ok=True)
    np.save(f, x)
    return x


def load_cached(sid: str, key: str) -> np.ndarray:
    """listening_batch 결과(a_final, vocals 등). 곡에 따라 .npy 또는 state.npz에 있다."""
    f = LISTEN / sid / f"{key}.npy"
    if f.exists():
        return np.load(f)
    return np.load(LISTEN / sid / "state.npz")[key]


def run(sids: list[str]) -> None:
    import soundfile as sf
    from audio_separator.separator import Separator
    from mrengine.audio_io import SR, fit_length
    work = OUT / "_work"
    work.mkdir(parents=True, exist_ok=True)
    sep = Separator(model_file_dir=str(ENGINE / "models"), output_dir=str(work), output_format="WAV",
                    normalization_threshold=1.0, sample_rate=SR, log_level=30)
    sep._model_checksums = {}  # 체크섬 실패 시 운영 모델을 지우는 동작을 막는다(12-06 사고)
    sep.load_model(MODEL)
    rx = re.compile(r"_\(([^)]+)\)_")
    for sid in sids:
        mix = load_mix(sid)
        mr = load_cached(sid, "a_final")
        for tag, x in (("mix_demucs", mix), ("mr_demucs", mr)):
            d = OUT / sid / tag
            if (d / "_done").exists():
                continue
            t0 = time.time()
            inp = work / "input.wav"
            p = max(1.0, float(np.max(np.abs(x))) / 0.9)
            sf.write(str(inp), (x / p).T, SR, subtype="FLOAT")
            outs = sep.separate(str(inp))
            d.mkdir(parents=True, exist_ok=True)
            for o in outs:
                pth = Path(o) if Path(o).is_absolute() else work / o
                m = rx.search(pth.name)
                if m:
                    y, _ = sf.read(str(pth), dtype="float32", always_2d=True)
                    y = y.T * p
                    if y.shape[0] != x.shape[0]:
                        y = np.repeat(y[:1], x.shape[0], 0) if y.shape[0] == 1 else y[: x.shape[0]]
                    np.save(d / f"{m.group(1).lower()}.npy", fit_length(y, x.shape[1]).astype(np.float32))
                pth.unlink(missing_ok=True)
            inp.unlink(missing_ok=True)
            (d / "_done").write_text("ok")
            print(f"{sid} {tag}: {time.time()-t0:.0f}s", flush=True)
        gc.collect()


if __name__ == "__main__":
    run(sys.argv[1:])

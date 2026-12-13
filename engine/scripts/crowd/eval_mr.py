"""관객 소리 제거를 MR 뒤에 붙여도 되는지 판정 (대표 지시 2026-12-13).

기본 보컬 제거에 넣으려면 두 가지를 봐야 한다.
  1) 시간: 곡 하나에 몇 초가 더 드나
  2) 품질: 관객 소리가 없는 곡(스튜디오·합창)의 MR을 깎지 않나 → 지운 몫이 작아야 한다
합창 시험지(정답 MR 있음)는 runs/G1.5C 로 써서 bench.py score 로 SDR을 비교한다.

  .venv/Scripts/python scripts/crowd/eval_mr.py run
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[3]
ENGINE = ROOT / "engine"
OUT = ENGINE / "out" / "research" / "crowd" / "mr_eval"
BENCH = ENGINE / "out" / "research" / "choirset" / "runs"
LIS = ENGINE / "out" / "listening"
MODEL = "mel_band_roformer_crowd_aufr33_viperx_sdr_8.7144.ckpt"
SR = 44100


def items() -> list[tuple[str, str, Path]]:
    out = [(f"bench_{d.name}", "choir_bench", d / "mr_restored.wav") for d in sorted((BENCH / "G1.5").iterdir())]
    kind = {"s05": "live", "s06": "live", "s07": "live"}
    for i in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 18, 19, 20]:
        sid = f"s{i:02d}"
        p = LIS / sid / "A_mr.wav"
        if p.exists():
            out.append((sid, kind.get(sid, "studio"), p))
    return out


def windows_db(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """1초마다 10log(지운 몫 에너지 / MR 에너지). 조용한 초(MR -50dB 미만)는 뺀다."""
    n = min(len(x), len(y)) // SR
    ex = np.array([np.mean(x[i * SR:(i + 1) * SR] ** 2) for i in range(n)])
    ey = np.array([np.mean(y[i * SR:(i + 1) * SR] ** 2) for i in range(n)])
    loud = 10 * np.log10(ex + 1e-12) > -50
    return 10 * np.log10(ey[loud] / (ex[loud] + 1e-12) + 1e-12)


def run() -> None:
    from audio_separator.separator import Separator

    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / "tmp"
    sep = Separator(model_file_dir=str(ENGINE / "models"), output_dir=str(tmp), output_format="WAV",
                    normalization_threshold=1.0, sample_rate=SR)
    sep.load_model(MODEL)
    res = {}
    for key, kind, src in items():
        inp = OUT / "in.wav"
        shutil.copy(src, inp)
        x, _ = sf.read(inp, dtype="float32")
        t = time.perf_counter()
        outs = sep.separate(str(inp))
        dt = time.perf_counter() - t
        nocrowd = None
        for o in outs:
            p = Path(o) if Path(o).is_absolute() else tmp / o
            if "(other)" in p.name.lower():
                nocrowd, _ = sf.read(p, dtype="float32")
            p.unlink()
        n = min(len(x), len(nocrowd))
        removed = x[:n] - nocrowd[:n]
        w = windows_db(x[:n], removed)
        res[key] = {"kind": kind, "dur_s": round(n / SR), "sec": round(dt, 1),
                    "removed_db_all": round(float(10 * np.log10(np.mean(removed ** 2) / np.mean(x[:n] ** 2))), 1),
                    "removed_db_p95": round(float(np.percentile(w, 95)), 1),
                    "removed_db_max": round(float(w.max()), 1)}
        if kind == "choir_bench":
            d = BENCH / "G1.5C" / key.removeprefix("bench_")
            d.mkdir(parents=True, exist_ok=True)
            y = x.copy()
            y[:n] = nocrowd[:n]
            sf.write(d / "mr_restored.wav", y, SR, subtype="FLOAT")
        print(key, res[key], flush=True)
        (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    {"run": run}[sys.argv[1]]()

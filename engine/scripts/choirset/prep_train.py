"""mr2 1단계(12-11): 동호회 합창 녹음을 학습 재료(정렬한 mr·voice, float16 npy)로 저장.

    cd engine && .venv/Scripts/python scripts/choirset/prep_train.py

- 학습 곡: Circle of Life, Steal Your Rock N Roll, 파사드 (mr·voice 둘 다) + 로렐라이(voice만, MR 파일에 목소리 섞임)
- 시험 곡(학습 금지): You'll be found, 해바라기 → bench.py 시험지 c03·c06로만 채점
- Raise you up: 육성 파일 오류 → 제외(대표 교체 뒤 추가)
정렬·이득은 bench.build와 같은 방식(mix ≈ g_mr·shift(mr) + g_v·voice).
저장: engine/out/data/choir_npy/<sid>_{mr,voice}.npy + index.json (커밋 안 함)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from align import lag_of, shift  # noqa: E402
from check import ROOT, kind, load_audio  # noqa: E402

SR = 44100
OUT = HERE.parents[1] / "out" / "data" / "choir_npy"
TRAIN = ("Circle of Life", "Steal Your Rock N Roll", "파사드")
VOICE_ONLY = ("로렐라이 언덕의 여인들",)
HELD_OUT = ("You'll be found", "해바라기")


def files(name):
    return {kind(f): f for f in (ROOT / name).glob("*.mp3")}


def main():
    assert not set(HELD_OUT) & set(TRAIN + VOICE_ONLY)
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for i, name in enumerate(TRAIN + VOICE_ONLY):
        fs = files(name)
        x = {k: load_audio(str(p)) for k, p in fs.items()}
        n = x["mix"].shape[1]
        v = shift(x["voice"], 0, n)
        r = (x["mix"] - v).mean(0)
        L, cc = lag_of(r, x["mr"].mean(0), 10 * SR)
        mr = shift(x["mr"], L, n)
        g, *_ = np.linalg.lstsq(np.stack([mr.ravel(), v.ravel()], 1), x["mix"].ravel(), rcond=None)
        mr, v = g[0] * mr, g[1] * v
        res = x["mix"] - mr - v
        res_db = 10 * np.log10(np.mean(res ** 2) / np.mean(x["mix"] ** 2) + 1e-12)
        sid = f"t{i:02d}"
        e = {"sid": sid, "name": name, "lag": L, "corr": round(cc, 3), "g_mr": float(g[0]), "g_v": float(g[1]),
             "res_db": round(float(res_db), 1), "sec": round(n / SR, 1), "voice": f"{sid}_voice.npy"}
        np.save(OUT / e["voice"], v.astype(np.float16))
        if name not in VOICE_ONLY:
            e["mr"] = f"{sid}_mr.npy"
            np.save(OUT / e["mr"], mr.astype(np.float16))
        index.append(e)
        print(e, flush=True)
        del x, mr, v, res
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

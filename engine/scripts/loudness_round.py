"""청취 라운드 loudness-r1 클립 만들기 (이름 가린 X/Y). 정답표는 engine/out에만.

    cd engine && .venv/Scripts/python scripts/loudness_round.py

A = 지금 엔진(a_final), B = 후보 LR(fix_LR.npy, loudness_fix.py). 두 곡 전체에 같은 배율(finalize_pair)을 건 뒤 자른다.
클립 양끝 20ms 페이드(클릭 방지).
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))

from mrengine.audio_io import SR, write_wav  # noqa: E402
from mrengine.pipeline import finalize_pair  # noqa: E402

OUT = ENGINE / "out" / "listening"
ROUND = "2026-12-06-loudness-r1"
CLIPS = ROOT / "listening" / "rounds" / ROUND / "clips"
B_KEY = "LR"

# (번호, 곡, 시작초, 끝초) — loudness_fix.log의 출렁임 사건 위치에서 고름
PAIRS = [
    ("01", "s02", 38, 54),    # Circle of Life (대표 지적 r1 03-1), 음량 보정 +6dB 1.7초 46.4~48.1
    ("02", "s06", 47, 62),    # 금지된 사랑(라이브), +6dB 구간 14곳 중 49.7~57.8
    ("03", "s09", 35, 50),    # 겟세마네, 38.1~48.2
    ("04", "s01", 140, 155),  # Bohemian Rhapsody, 143.3~150.3
    ("05", "s16", 84, 99),    # Nella fantasia(라이브), 85.4~97.1
    ("06", "s07", 111, 126),  # 에스메랄다(라이브), 114.4~123.3
    ("07", "s19", 54, 69),    # 주기도문, 56.9~66.7
]


def load_a(sid):
    d = OUT / sid
    if (d / "a_final.npy").exists():
        return np.load(d / "a_final.npy")
    return np.load(d / "state.npz")["a_final"]


def fade(x, ms=20):
    k = int(SR * ms / 1000)
    r = np.linspace(0, 1, k, dtype=np.float32)
    x = x.copy()
    x[:, :k] *= r
    x[:, -k:] *= r[::-1]
    return x


def main(pairs=PAIRS):
    CLIPS.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261206)
    key = []
    cache = {}
    for no, sid, a, b in pairs:
        if sid not in cache:
            A = load_a(sid)
            B = np.load(OUT / sid / f"fix_{B_KEY}.npy")
            cache = {sid: finalize_pair(A, B)}
        A, B = cache[sid]
        s, e = int(a * SR), int(b * SR)
        x_is_a = rng.random() < 0.5
        X, Y = (A, B) if x_is_a else (B, A)
        write_wav(CLIPS / f"{no}_X.wav", fade(X[:, s:e]))
        write_wav(CLIPS / f"{no}_Y.wav", fade(Y[:, s:e]))
        d = X[:, s:e] - Y[:, s:e]
        diff_db = 20 * np.log10(np.sqrt(np.mean(d.astype(np.float64) ** 2)) / np.sqrt(np.mean(A[:, s:e].astype(np.float64) ** 2)) + 1e-12)
        key.append({"clip": no, "song": sid, "X": "A" if x_is_a else "B", "start_s": a, "end_s": b, "B": B_KEY, "diff_vs_clip_db": round(float(diff_db), 1)})
    (OUT / f"{ROUND}_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(key, ensure_ascii=False))


if __name__ == "__main__":
    main()

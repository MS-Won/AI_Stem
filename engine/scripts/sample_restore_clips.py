"""샘플 복원 청취 파일(MP3 320k) 만들기: 원곡 -> 지금 엔진 -> 복원본.

    .venv/Scripts/python scripts/sample_restore_clips.py 01 studio s15/drums_32_46 [start_s end_s]

case 폴더(out/research/sample_restore/<case>)의 mix/now/restored.npy를 같은 배율로 맞춰(세 파일 중 최대 피크를 -1 dBFS)
listening/rounds/2026-12-07-sample-restore-r1/clips/<번호>_<live|studio>_<곡>_<1orig|2now|3restored>.mp3 로 쓴다.
start/end(클립 안 초)를 주면 그 부분만 자른다. 앞뒤 20ms 페이드.
"""
import sys
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE / "src"))
from mrengine.audio_io import SR, write_mp3  # noqa: E402

CASES = ENGINE / "out" / "research" / "sample_restore"
ROUND = ENGINE.parent / "listening" / "rounds" / "2026-12-07-sample-restore-r1" / "clips"


def make(no: str, kind: str, case: str, a: float | None = None, b: float | None = None) -> list[Path]:
    d = CASES / case
    xs = {k: np.load(d / f"{k}.npy") for k in ("mix", "now", "restored")}
    if a is not None:
        xs = {k: v[:, int(a * SR):int(b * SR)] for k, v in xs.items()}
    g = 10 ** (-1 / 20) / max(float(np.abs(v).max()) for v in xs.values())
    f = int(0.02 * SR)
    w = np.ones(next(iter(xs.values())).shape[1], np.float32)
    w[:f] = np.linspace(0, 1, f)
    w[-f:] = np.linspace(1, 0, f)
    ROUND.mkdir(parents=True, exist_ok=True)
    sid, br = case.split("/")
    out = []
    for i, k in enumerate(("mix", "now", "restored"), 1):
        p = ROUND / f"{no}_{kind}_{sid}_{br.split('_')[0]}_{i}{['orig', 'now', 'restored'][i - 1]}.mp3"
        write_mp3(p, (xs[k] * g * w).astype(np.float32))
        out.append(p)
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    rng = (float(args[3]), float(args[4])) if len(args) >= 5 else (None, None)
    for p in make(args[0], args[1], args[2], *rng):
        print(p)

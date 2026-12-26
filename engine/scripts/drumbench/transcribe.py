"""드럼 시험지 채보 (2026-12-26 연구). 문항마다 단계별 입력을 채보해 hits_<방법>_<단계>.json({분류: [초]})을 쓴다.
단계: clean = drums.wav(깨끗한 드럼, 방법 자체 한계), sep = sep_drums.mp3(실제 Sound 분리 뒤), mix = mix.wav(분리 없이 원곡)
방법: band = 주파수 대역별 소리 시작 세기(학습 없음, 바닥 기준). BD·SD·HH만 낸다(TT·CY는 비움).
      own = 우리 CRNN(scripts/drumbench/train_adt.py, CC BY 데이터로 학습) — 가중치 경로는 --ckpt
사용: out/venv_amt/Scripts/python scripts/drumbench/transcribe.py <시험지 폴더> <방법> [단계,단계] [--ckpt 파일] [--tag 이름]
      한 곡: transcribe.py <오디오> <방법> --file <출력 json> [--ckpt 파일]
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

import librosa
import numpy as np

CLASSES = ["BD", "SD", "TT", "HH", "CY"]
STAGE_FILE = {"clean": "drums.wav", "sep": "sep_drums.mp3", "mix": "mix.wav"}
SR = 44100
HOP = 441  # 100 fps


def _band_env(S: np.ndarray, freqs: np.ndarray, lo: float, hi: float) -> np.ndarray:
    m = (freqs >= lo) & (freqs < hi)
    e = np.log1p(100 * S[m]).mean(axis=0)
    flux = np.maximum(0, np.diff(e, prepend=e[:1]))
    return flux / (flux.max() + 1e-9)


def _peaks(env: np.ndarray, delta: float) -> list[float]:
    idx = librosa.util.peak_pick(env, pre_max=3, post_max=3, pre_avg=10, post_avg=3, delta=delta, wait=5)
    return [float(i * HOP / SR) for i in idx]


def band(path: Path, **_) -> dict[str, list[float]]:
    y, _ = librosa.load(str(path), sr=SR, mono=True)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=HOP))
    f = librosa.fft_frequencies(sr=SR, n_fft=2048)
    bd = _band_env(S, f, 30, 120)
    sd = 0.5 * _band_env(S, f, 150, 400) + 0.5 * _band_env(S, f, 1500, 5000)
    hh = _band_env(S, f, 7000, 16000)
    return {"BD": _peaks(bd, 0.12), "SD": _peaks(sd, 0.12), "TT": [], "HH": _peaks(hh, 0.08), "CY": []}


def own(path: Path, ckpt: str | None = None, **_) -> dict[str, list[float]]:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from adt_model import transcribe_file
    return transcribe_file(path, ckpt)


METHODS = {"band": band, "own": own}


def main() -> int:
    src = Path(sys.argv[1])
    method = sys.argv[2]
    fn = METHODS[method]
    ckpt = sys.argv[sys.argv.index("--ckpt") + 1] if "--ckpt" in sys.argv else None
    tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else method
    if "--file" in sys.argv:
        dst = Path(sys.argv[sys.argv.index("--file") + 1])
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(fn(src, ckpt=ckpt)), encoding="utf-8")
        return 0
    stages = sys.argv[3].split(",") if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else ["clean", "sep", "mix"]
    for d in sorted(p for p in src.iterdir() if p.is_dir() and (p / "truth.mid").exists()):
        for st in stages:
            a = d / STAGE_FILE[st]
            dst = d / f"hits_{tag}_{st}.json"
            if not a.exists() or dst.exists():
                continue
            dst.write_text(json.dumps(fn(a, ckpt=ckpt)), encoding="utf-8")
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

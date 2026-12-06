"""r02(01 Circle of Life 0:33~0:58) 청취 파일과 시간대별 남은 양 (연구소 2026-12-07).

    cd engine && .venv/Scripts/python scripts/overnight/listen_r02.py [--cpu] ckpt1 [ckpt2 ...]

출력: out/research/ft_eval/listen/r02/{00_mix, 01_KIM, 02_<ckpt>...}.wav (반주 = 믹스 - 보컬 추정, A1 투영 적용)
      그리고 1초 단위 중역(250~4k) 남은 양(dB, MR/믹스) 표.
"""
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[1] / "src"))
import ft_common as F  # noqa: E402
from sepbench2 import CLIPS  # noqa: E402
from separation_bench import clamp_mix  # noqa: E402
from mrengine.audio_io import write_wav  # noqa: E402
from mrengine.spectral import stft  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
dev = "cpu" if "--cpu" in sys.argv else "cuda"
cid = "r02"
M = np.load(CLIPS / cid / "M.npy")
out = F.ENGINE / "out" / "research" / "ft_eval" / "listen" / cid
out.mkdir(parents=True, exist_ok=True)
write_wav(out / "00_mix.wav", M)
SM = stft(M)
fr = np.fft.rfftfreq(4096, 1 / 44100)[: SM.shape[1]]
mid = (fr >= 250) & (fr < 4000)
rows = {}
for i, ck in enumerate([None] + args, 1):
    m = F.build_model()
    if ck:
        m.load_state_dict(torch.load(ck, map_location="cpu", weights_only=False)["model"])
    m = m.to(dev)
    v = F.separate_vocals(m, M, device=dev)
    mr = clamp_mix(M - v, M)
    name = "KIM" if ck is None else Path(ck).parent.name + "_" + Path(ck).stem
    write_wav(out / f"{i:02d}_{name}.wav", np.clip(mr, -1, 1))
    S = stft(mr)
    pm = (np.abs(SM[:, mid]) ** 2).sum(axis=(0, 1))
    pr = (np.abs(S[:, mid]) ** 2).sum(axis=(0, 1))
    fps = 44100 / 1024
    secs = int(len(pm) / fps)
    rows[name] = [10 * np.log10(pr[int(s * fps):int((s + 1) * fps)].sum() / max(pm[int(s * fps):int((s + 1) * fps)].sum(), 1e-12)) for s in range(secs)]
    del m
print("초(클립/원곡) " + " ".join(f"{s:>5d}" for s in range(len(next(iter(rows.values()))))))
print("원곡 시각     " + " ".join(f"{(33+s)//60}:{(33+s)%60:02d}" for s in range(len(next(iter(rows.values()))))))
for k, r in rows.items():
    print(f"{k[:13]:<13} " + " ".join(f"{x:5.1f}" for x in r))

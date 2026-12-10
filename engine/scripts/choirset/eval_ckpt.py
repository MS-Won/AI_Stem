"""mr2 채점(12-11): 체크포인트로 '분리 단계만' MR을 만들어 합창 시험지로 채점.

    cd engine && .venv/Scripts/python scripts/choirset/eval_ckpt.py KIM0 models/research_ft/mr2/keep_01000.pt [...]

- KIM0 = Kim 원본(같은 추론 함수) → 출발점. 체크포인트와 조건이 같다.
- MR = A1(원곡 - 보컬 추정), runs/<태그>/<sid>/mr_restored.wav 로 저장 → bench.score와 같은 지표.
- 시험곡 c03(You'll be found)·c06(해바라기)은 학습에 안 씀. c00·c02·c05는 학습곡(외웠는지 보는 참고용).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1]
for p in (HERE, HERE.parent, HERE.parent / "overnight", ENGINE / "src"):
    sys.path.insert(0, str(p))
import bench as B  # noqa: E402
import ft_common as F  # noqa: E402
from mrengine.audio_io import load_audio, write_wav  # noqa: E402
from mrengine.spectral import istft, stft  # noqa: E402
from separation_bench import clamp_mix  # noqa: E402


def a1(x, mix):
    return np.stack([istft(clamp_mix(stft(x[c:c + 1]), stft(mix[c:c + 1])), mix.shape[1])[0] for c in range(mix.shape[0])])


def tag_of(name):
    return name if name == "KIM0" else "MR2_" + Path(name).parent.name + "_" + Path(name).stem.replace("keep_", "").replace("step_", "")


def main():
    torch.cuda.set_per_process_memory_fraction(0.4, 0)
    for name in sys.argv[1:]:
        tag = tag_of(name)
        m = F.build_model()
        if name != "KIM0":
            m.load_state_dict(torch.load(ENGINE / name, map_location="cpu", weights_only=False)["model"])
        m = m.cuda().eval()
        for d in sorted(p for p in B.TEST.iterdir() if p.is_dir()):
            out = B.OUT / "runs" / tag / d.name
            if (out / "mr_restored.wav").exists():
                continue
            mix = load_audio(str(d / "mix.wav"))
            v = F.separate_vocals(m, mix, device="cuda")
            out.mkdir(parents=True, exist_ok=True)
            write_wav(out / "mr_restored.wav", a1(mix - v, mix).astype(np.float32))
            print(tag, d.name, flush=True)
        del m
        torch.cuda.empty_cache()
        B.score(tag)


if __name__ == "__main__":
    main()

"""과제 2: 'other' -> 현악 / 나머지 맛보기 평가 (연구소 2026-12-07 밤샘).

    cd engine && .venv/Scripts/python scripts/overnight/strings_eval.py --ckpt models/research_ft/str1/step_XXXXX.pt

입력: 2일째 stem6 조사에서 만든 htdemucs 'other' 30초(out/research/stem6/<sid>/htdemucs_other.wav)
  s09 겟세마네 0:10~0:40, s16 Nella fantasia 3:10~3:40.
출력: out/research/strings/<sid>/{00_other,01_strings,02_rest}.wav + 합성 검증(Slakh 검증곡) SDR.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ft_common as F  # noqa: E402

OUT = F.ENGINE / "out" / "research" / "strings"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    a = ap.parse_args()
    m = F.build_model()
    m.load_state_dict(torch.load(a.ckpt, map_location="cpu", weights_only=False)["model"])
    m = m.cuda().eval()
    res = {}
    # 합성 검증: 현악 SDR(조각 추론), 기준 = '아무것도 안 함'(현악 = other 전체 * 비율 0)과 비교하려고 입력 그대로의 SDR도 같이
    rng = np.random.default_rng(99)
    tr = F.strings_tracks("val")
    sd, base = [], []
    while len(sd) < 24:
        M, S = F.make_strings_example(tr, 10 * F.SR, rng)
        if F.rms(S) < 1e-3 or F.rms(M - S) < 1e-3:  # 현악이나 나머지가 조용한 조각은 SDR이 정의되지 않아 뺀다
            continue
        s = F.separate_vocals(m, M)
        sd.append(10 * np.log10(np.sum(S ** 2) / max(np.sum((s - S) ** 2), 1e-12)))
        # 기준: 최적 크기의 믹스 자체(현악 = a*M), 분리를 전혀 못 했을 때의 SDR
        aa = float(np.sum(M * S) / max(np.sum(M * M), 1e-12))
        base.append(10 * np.log10(np.sum(S ** 2) / max(np.sum((aa * M - S) ** 2), 1e-12)))
    res["synthetic_strings_sdr"] = float(np.mean(sd))
    res["synthetic_baseline_sdr"] = float(np.mean(base))
    res["synthetic_strings_sdr_median"] = float(np.median(sd))
    res["synthetic_baseline_sdr_median"] = float(np.median(base))
    for sid in ["s09", "s16"]:
        x, sr = sf.read(F.ENGINE / "out" / "research" / "stem6" / sid / "htdemucs_other.wav", dtype="float32", always_2d=True)
        x = x.T
        s = F.separate_vocals(m, x)
        r = x - s
        d = OUT / sid
        d.mkdir(parents=True, exist_ok=True)
        for nm, y in [("00_other", x), ("01_strings", s), ("02_rest", r)]:
            sf.write(d / f"{nm}.wav", np.clip(y, -1, 1).T, sr, subtype="PCM_16")
        e = lambda y: float(10 * np.log10(np.mean(y ** 2) + 1e-12))
        res[sid] = dict(other_db=e(x), strings_db=e(s), rest_db=e(r))
    (OUT / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()

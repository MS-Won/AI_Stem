"""빈 구간 검증용: 원곡 믹스(합창 포함)를 같은 방식으로 악기별로 나눈다 (연구소 2026-12-09, 연구 전용).
str5는 목소리를 거의 안 끌어오므로(voice -69dB) 원곡에서 뽑은 현악 = '합창 밑에 원래 있던 현악'의 근사.
'MR 트랙은 조용한데 원곡 트랙은 소리가 있는 곳' = 진짜 빈 구간(쉼표와 구별).
    cd engine && .venv/Scripts/python scripts/resynth/sep_orig.py s00 s09
출력: out/research/resynth/<sid>/orig_{strings,piano,guitar}.wav
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "strings"))
import sc  # noqa: E402

OUT = sc.ENGINE / "out" / "research" / "resynth"


def main():
    sc.cap_gpu(0.45)
    from round2_build import free, no_checksum_sep, sep_all_stems
    sids = sys.argv[1:]
    for model, keys in (("htdemucs.yaml", {"other": "orig_ht_other"}),
                        ("htdemucs_6s.yaml", {"piano": "orig_piano", "guitar": "orig_guitar"})):
        raw = no_checksum_sep(model, OUT / "_work")
        for sid in sids:
            o = sc.read(OUT / sid / "orig.wav")
            st = sep_all_stems(raw, o, OUT / "_work")
            for k, nm in keys.items():
                sc.write(OUT / sid / f"{nm}.wav", st[k])
            print(sid, model, flush=True)
        del raw
        free()
    from eval_strings import runner
    f, m = runner("ckpt:models/research_ft/str5/keep_14000.pt")
    for sid in sids:
        y = f(sc.read(OUT / sid / "orig_ht_other.wav"))
        sc.write(OUT / sid / "orig_strings.wav", y)
        print(sid, "orig_strings", round(float(10 * np.log10(np.mean(y ** 2) + 1e-12)), 1), flush=True)


if __name__ == "__main__":
    main()

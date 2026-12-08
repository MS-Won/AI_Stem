"""빈 구간 검증: 원곡 믹스(합창 포함)의 htdemucs other에 str5를 돌려, 빈 구간에 원곡에는 현악이 있었는지 본다.
(연구소 2026-12-09) str5는 목소리를 거의 안 끌어옴(voice -69dB)이라 원곡에서도 현악만 뽑힌다고 가정.
    cd engine && .venv/Scripts/python scripts/resynth/check_orig_strings.py s00 s09
출력: out/research/resynth/<sid>/strings_from_orig_win.wav (창 ±5초), gapcheck.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "strings"))
import sc  # noqa: E402

OUT = sc.ENGINE / "out" / "research" / "resynth"


def edb(x):
    return float(10 * np.log10(np.mean(x ** 2) + 1e-12))


def main():
    sc.cap_gpu(0.45)
    from round2_build import free, no_checksum_sep, sep_all_stems
    sids = sys.argv[1:]
    raw = no_checksum_sep("htdemucs.yaml", OUT / "_work")
    oth = {}
    for sid in sids:
        plan = json.loads((OUT / sid / "plan.json").read_text(encoding="utf-8"))
        t0, t1 = plan["window"][0] - 5, plan["window"][1] + 5
        o = sc.read(OUT / sid / "orig.wav")[:, int(t0 * sc.SR):int(t1 * sc.SR)]
        oth[sid] = (t0, sep_all_stems(raw, np.ascontiguousarray(o), OUT / "_work")["other"])
    del raw
    free()
    from eval_strings import runner
    f, m = runner("ckpt:models/research_ft/str5/keep_14000.pt")
    for sid in sids:
        t0, x = oth[sid]
        y = f(x)
        sc.write(OUT / sid / "strings_from_orig_win.wav", y)
        plan = json.loads((OUT / sid / "plan.json").read_text(encoding="utf-8"))
        mrs = sc.read(OUT / sid / "strings.wav")
        rep = []
        for gs, ge in plan["inst"]["strings"]["gaps"]:
            if gs < t0 or ge > t0 + y.shape[1] / sc.SR:
                continue
            a, b = int((gs - t0) * sc.SR), int((ge - t0) * sc.SR)
            pa, pb = int((gs - 1.5 - t0) * sc.SR), a
            rep.append({"gap": [gs, ge], "orig_strings_db": round(edb(y[:, a:b]), 1),
                        "mr_strings_db": round(edb(mrs[:, int(gs * sc.SR):int(ge * sc.SR)]), 1),
                        "orig_strings_before_db": round(edb(y[:, max(0, pa):pb]), 1)})
            print(sid, rep[-1], flush=True)
        (OUT / sid / "gapcheck.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

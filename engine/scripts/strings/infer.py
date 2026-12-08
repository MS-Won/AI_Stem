"""청취 구간 4곳에 현악 모델 적용 (연구소 2026-12-08).

    cd engine && .venv/Scripts/python scripts/strings/infer.py <모델> <태그>
    모델: str1 | gilliaan | mega53 | ckpt:models/research_ft/<run>/step_XXXXX.pt
출력: out/research/strings2/infer/<태그>/<sid>.wav  (입력 = 지금 Stem '그 밖', sc.other_input)
"""
from __future__ import annotations

import sys

import numpy as np

import sc
from eval_strings import runner


def main():
    sc.cap_gpu(0.5)
    name, tag = sys.argv[1], sys.argv[2]
    f, _ = runner(name)
    for sid in sc.ALL_CLIPS:
        x = sc.other_input(sid)
        y = f(x)
        sc.write(sc.OUT / "infer" / tag / f"{sid}.wav", y)
        e = lambda v: round(float(10 * np.log10(np.mean(v ** 2) + 1e-12)), 1)
        print(tag, sid, "other", e(x), "strings", e(y), flush=True)


if __name__ == "__main__":
    main()

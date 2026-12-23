"""피아노 분리기가 '모노·가운데 피아노'를 버리는지 잰다 (연구소 2026-12-24, pno3).

실제 곡 3개(real2/<곡>)의 비교 기준 C 피아노(sw_piano.wav, 측정 전용)를 다른 소리 없이 그대로 넣고,
분리기가 그 피아노를 얼마나 남기나(keep, dB, 0이 전부 남김)를 원래 스테레오 / 모노(좌우 평균)로 잰다.
- 카레 피아노는 원래 완전 모노(좌우 상관 1.0) → pno1·pno2 keep 약 -17dB(크기를 바꿔도 같음).
- 겟세마네 피아노는 넓은 스테레오 → 원래대로는 keep 약 -0.6dB, 모노로 바꾸면 떨어진다.

사용: cd engine && .venv/Scripts/python scripts/inst/pno_stereo_probe.py pno2=models/research_ft/pno2/keep_12000.pt pno3=...
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pno_score_eval as P  # noqa: E402


def keep_db(ex, x: np.ndarray) -> float:
    y = ex.extract(x)
    a = float(np.sum(y * x) / max(np.sum(x * x), 1e-12))
    return round(20 * float(np.log10(max(a, 1e-6))), 1)


def main() -> int:
    out = P.OUT / "stereo_probe.json"
    res = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    for name, path in (a.split("=", 1) for a in sys.argv[1:]):
        ex = P.extractor(P.ENGINE / path)
        r = {}
        for song in P.SONGS:
            pn = P.load(P.REAL / song / "sw_piano.wav")
            mono = np.repeat(pn.mean(0, keepdims=True), 2, 0)
            r[song] = {"stereo": keep_db(ex, pn), "mono": keep_db(ex, mono), "lr_corr": round(float(np.corrcoef(pn[0], pn[1])[0, 1]), 3)}
        res[name] = r
        print(name, json.dumps(r, ensure_ascii=False), flush=True)
        del ex
        torch.cuda.empty_cache()
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

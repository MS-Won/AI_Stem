"""드럼 채보 채점 (2026-12-26 연구). 분류별 타격 시각 F1(mir_eval onset, 허용 ±50ms).
정답 MIDI(Groove, Roland TD-11 번호)를 5분류로 묶는다: BD 베이스드럼, SD 스네어, TT 탐, HH 하이햇, CY 심벌·라이드.
사용: out/venv_amt/Scripts/python scripts/drumbench/score.py <시험지 폴더> [방법들(쉼표)]
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

import mir_eval
import numpy as np
import pretty_midi

CLASSES = ["BD", "SD", "TT", "HH", "CY"]
GM_TO_CLASS = {35: "BD", 36: "BD", 37: "SD", 38: "SD", 39: "SD", 40: "SD",
               41: "TT", 43: "TT", 45: "TT", 47: "TT", 48: "TT", 50: "TT", 58: "TT",
               22: "HH", 26: "HH", 42: "HH", 44: "HH", 46: "HH",
               49: "CY", 51: "CY", 52: "CY", 53: "CY", 55: "CY", 57: "CY", 59: "CY"}
WIN = 0.05


def truth_hits(mid: Path) -> dict[str, np.ndarray]:
    pm = pretty_midi.PrettyMIDI(str(mid))
    out = {c: [] for c in CLASSES}
    for inst in pm.instruments:
        for n in inst.notes:
            c = GM_TO_CLASS.get(n.pitch)
            if c:
                out[c].append(n.start)
    return {c: np.unique(np.round(np.array(v), 3)) for c, v in out.items()}


def counts(ref: np.ndarray, est: np.ndarray) -> tuple[int, int, int]:
    if len(ref) == 0 or len(est) == 0:
        return 0, len(ref), len(est)
    m = mir_eval.util.match_events(ref, est, WIN)
    return len(m), len(ref), len(est)


def main() -> int:
    exam = Path(sys.argv[1])
    methods = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    items = sorted(p for p in exam.iterdir() if p.is_dir() and (p / "truth.mid").exists())
    tot: dict[tuple[str, str], dict[str, list[int]]] = {}
    for d in items:
        ref = truth_hits(d / "truth.mid")
        for f in sorted(d.glob("hits_*_*.json")):
            _, meth, st = f.stem.split("_", 2)
            if methods and meth not in methods:
                continue
            est = json.loads(f.read_text(encoding="utf-8"))
            acc = tot.setdefault((meth, st), {c: [0, 0, 0] for c in CLASSES})
            for c in CLASSES:
                tp, nr, ne = counts(ref[c], np.array(sorted(est.get(c, []))))
                acc[c][0] += tp
                acc[c][1] += nr
                acc[c][2] += ne
    res = {}
    print(f"{'방법/단계':16s} " + " ".join(f"{c:>6s}" for c in CLASSES) + "   전체(F1 P R)")
    for (meth, st), acc in sorted(tot.items()):
        row = {}
        for c in CLASSES:
            tp, nr, ne = acc[c]
            p = tp / ne if ne else 0.0
            r = tp / nr if nr else 0.0
            row[c] = {"f1": round(2 * p * r / (p + r), 3) if p + r else 0.0, "p": round(p, 3), "r": round(r, 3), "n_ref": nr}
        TP = sum(a[0] for a in acc.values())
        NR = sum(a[1] for a in acc.values())
        NE = sum(a[2] for a in acc.values())
        P = TP / NE if NE else 0
        R = TP / NR if NR else 0
        F = 2 * P * R / (P + R) if P + R else 0
        row["all"] = {"f1": round(F, 3), "p": round(P, 3), "r": round(R, 3)}
        res[f"{meth}_{st}"] = row
        print(f"{meth + '/' + st:16s} " + " ".join(f"{row[c]['f1']:6.3f}" for c in CLASSES) + f"   {F:.3f} {P:.3f} {R:.3f}")
    if tot:
        any_acc = next(iter(tot.values()))
        print("정답 타격 수:", {c: any_acc[c][1] for c in CLASSES})
    (exam / "scores.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""채보 결과(est/*.mid)를 정답(truth.mid)과 비교해 점수표를 만든다(mir_eval).

- 음 시작 F1: 음 높이가 같고 시작이 ±50ms 안이면 맞음. 가장 중요한 지표.
- 음 길이 포함 F1: 위 조건 + 끝나는 시점도 맞아야 함(음 길이의 20% 또는 50ms 안).
정밀도 = 적은 음 중 맞은 비율(잘못 적은 음이 적을수록 높음), 재현율 = 정답 음 중 찾은 비율.

사용: venv_amt/Scripts/python scripts/scorebench/score.py <시험지 폴더>
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import mir_eval
import numpy as np
import pretty_midi


def notes(path: Path):
    m = pretty_midi.PrettyMIDI(str(path))
    ns = [n for inst in m.instruments if not inst.is_drum for n in inst.notes]
    if not ns:
        return np.zeros((0, 2)), np.zeros(0)
    iv = np.array([[n.start, max(n.end, n.start + 0.01)] for n in ns])
    hz = np.array([mir_eval.util.midi_to_hz(n.pitch) for n in ns])
    return iv, hz


def main() -> int:
    exam = Path(sys.argv[1])
    table = defaultdict(list)
    for d in sorted(p for p in exam.iterdir() if p.is_dir() and (p / "truth.mid").exists()):
        ref_iv, ref_hz = notes(d / "truth.mid")
        for est in sorted((d / "est").glob("*.mid")) if (d / "est").exists() else []:
            est_iv, est_hz = notes(est)
            p, r, f, _ = mir_eval.transcription.precision_recall_f1_overlap(
                ref_iv, ref_hz, est_iv, est_hz, onset_tolerance=0.05, offset_ratio=None)
            _, _, fo, _ = mir_eval.transcription.precision_recall_f1_overlap(
                ref_iv, ref_hz, est_iv, est_hz, onset_tolerance=0.05, offset_ratio=0.2)
            table[est.stem].append({"item": d.name, "P": p, "R": r, "F1": f, "F1_off": fo})
    summary = {}
    print(f"{'단계__모델':<18}{'문항':>4}{'정밀도':>8}{'재현율':>8}{'시작F1':>8}{'길이F1':>8}")
    for key in sorted(table):
        rows = table[key]
        mean = {k: float(np.mean([r[k] for r in rows])) for k in ("P", "R", "F1", "F1_off")}
        summary[key] = {"n": len(rows), **{k: round(v, 3) for k, v in mean.items()}, "items": rows}
        print(f"{key:<18}{len(rows):>4}{mean['P']:>8.3f}{mean['R']:>8.3f}{mean['F1']:>8.3f}{mean['F1_off']:>8.3f}")
    (exam / "scores.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

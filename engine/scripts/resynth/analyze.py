"""재연주 실험 3단계: 악기별 빈 구간 찾기 + 빈 구간 노트 추측 (연구소 2026-12-09, 연구 전용).

    cd engine && .venv/Scripts/python scripts/resynth/analyze.py s00 s09
출력: out/research/resynth/<sid>/plan.json (악기별 빈 구간, 규칙, 채운 노트), 30초 청취 창 후보
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import librosa
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core  # noqa: E402
from core import SR  # noqa: E402

ENGINE = Path(__file__).resolve().parents[2]
OUT = ENGINE / "out" / "research" / "resynth"
INSTS = ("strings", "piano", "guitar")
CH_HOP = 4096


def read(p):
    import soundfile as sf
    x, sr = sf.read(str(p), dtype="float32", always_2d=True)
    return x.T


def main():
    for sid in sys.argv[1:]:
        d = OUT / sid
        orig = read(d / "orig.wav")
        voc = read(d / "vocals_est.wav")
        mr = read(d / "mr.wav")
        chroma = librosa.feature.chroma_cqt(y=orig.mean(0), sr=SR, hop_length=CH_HOP)
        np.save(d / "chroma.npy", chroma)
        mr_db = core.env_db(mr)
        plan = {"chroma_hop": CH_HOP / SR, "inst": {}}
        for inst in INSTS:
            st = read(d / f"{inst}.wav")
            notes = json.loads((d / f"notes_{inst}.json").read_text())
            ost = read(d / f"orig_{inst}.wav")
            g3 = core.find_gaps_vs_orig(st, ost, notes)
            gaps = [g[:2] for g in g3]
            e = core.env_db(st)
            lvl = float(np.percentile(e, 95) - np.percentile(mr_db, 95))
            fills, infos = [], []
            for gs, ge in gaps:
                fn, info = core.fill_gap(inst, gs, ge, notes, chroma, CH_HOP / SR)
                fills += fn
                infos.append({"gap": [gs, ge], **info})
            plan["inst"][inst] = {"level_vs_mr_db": round(lvl, 1), "n_notes": len(notes), "gaps": gaps, "gap_diff_db": [g[2] for g in g3],
                                  "fills": [[round(a, 3), round(b, 3), int(p), round(float(m), 3), r] for a, b, p, m, r in fills],
                                  "infos": infos, "gap_total_s": round(sum(b - a for a, b in gaps), 1)}
            print(sid, inst, "level_vs_mr", round(lvl, 1), "gaps", len(gaps), "total", plan["inst"][inst]["gap_total_s"], flush=True)
        # 30초 창: 현악 빈 구간 총 길이가 가장 긴 곳(현악 0.6 + 다른 악기 0.2씩 가중)
        dur = orig.shape[1] / SR
        best, bt = None, -1
        for t0 in np.arange(0, dur - 30, 1.0):
            sc = 0.0
            for inst, wt in (("strings", 1.0), ("piano", 0.3), ("guitar", 0.3)):
                for gs, ge in plan["inst"][inst]["gaps"]:
                    # 창 끝 3초 안쪽에만 있는 빈 구간을 셈(앞뒤 맥락을 들을 수 있게)
                    sc += wt * max(0.0, min(ge, t0 + 27) - max(gs, t0 + 3))
            if sc > bt:
                best, bt = float(t0), sc
        plan["window"] = [best, best + 30]
        (d / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        print(sid, "window", plan["window"], "score", round(bt, 1), flush=True)
        for inst in INSTS:
            g = [x for x in plan["inst"][inst]["gaps"] if x[1] > best and x[0] < best + 30]
            print("   ", inst, "gaps in window", g)


if __name__ == "__main__":
    main()

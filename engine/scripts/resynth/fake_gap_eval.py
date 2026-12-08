"""재연주 실험 5단계: '가짜 빈 구간' 시험 (연구소 2026-12-09, 연구 전용).

진짜 빈 구간은 정답(원래 들렸어야 할 소리)이 없다. 그래서 악기가 또렷이 들리는 곳을 일부러 1.5초 지우고
(노트 목록도 그 구간에서 끊어 '빈 구간처럼' 만듦) 같은 규칙·같은 방식으로 채운 뒤, 지운 진짜 소리와 비교한다.
- 노트 추측 규칙(지속음/화음 구성음)이 맞았나: chroma_cos(채운 소리 vs 진짜, 크로마 코사인, 클수록 맞음)
- 음색이 닮았나: mel_shape_db, ltas_db(작을수록 닮음)
- 크기가 맞았나: level_err_db(채운 소리 - 진짜, 0에 가까울수록)
방식: A(곡 자체 노트 샘플), A2(곡 자체 구간 이어 붙이기), B(곡 자체 배음+잡음 모델), C(VSCO, 현악·피아노), S(사인파 바닥 기준)
샘플·음색 학습은 가짜 빈 구간 ±1초를 뺀 곡 전체에서 한다.

    cd engine && .venv/Scripts/python scripts/resynth/fake_gap_eval.py s00 s09
출력: out/research/resynth/<sid>/fakegap.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core  # noqa: E402
from core import HOP, SR  # noqa: E402
from render import logmel  # noqa: E402

ENGINE = HERE.parents[1]
OUT = ENGINE / "out" / "research" / "resynth"
VSCO_DIR = ENGINE / "out" / "vsco"
GLEN = 1.5
NFAKE = 8


def read(p):
    x, sr = sf.read(str(p), dtype="float32", always_2d=True)
    return x.T


def pick_fake(stem, notes, gaps, n=NFAKE):
    e = core.env_db(stem)
    from scipy.ndimage import percentile_filter
    L = percentile_filter(e, 80, size=int(12 / HOP) + 1, mode="nearest")
    gmax = np.percentile(e, 99)
    k = int(GLEN / HOP)
    good = (e > L - 10) & (e > gmax - 25)
    t = np.arange(len(e)) * HOP
    for gs, ge in gaps:
        good &= ~((t > gs - 2) & (t < ge + 2))
    run = np.convolve(good.astype(float), np.ones(k + int(2 / HOP)), "valid")
    cands = np.where(run >= k + int(2 / HOP) - 0.5)[0] + int(1 / HOP)
    picked = []
    rng = np.random.default_rng(3)
    rng.shuffle(cands)
    for c in cands:
        gs = c * HOP
        if all(abs(gs - p) > 12 for p in picked) and gs > 5 and gs + GLEN < len(e) * HOP - 5:
            picked.append(float(round(gs, 2)))
        if len(picked) >= n:
            break
    return sorted(picked)


def cut_notes(notes, gs, ge):
    out = []
    for s, e, p, a in notes:
        if e <= gs or s >= ge:
            out.append([s, e, p, a])
            continue
        if s < gs:
            out.append([s, gs, p, a])
        if e > ge:
            out.append([ge, e, p, a])
    return out


def chroma(y):
    c = librosa.feature.chroma_stft(y=y.mean(0), sr=SR, n_fft=8192, hop_length=2048)
    return c.mean(1)


def metrics(y, ref):
    if np.sqrt(np.mean(y ** 2)) < 1e-6:
        return {"silent": True}
    A, B = logmel(y), logmel(ref)
    n = min(A.shape[1], B.shape[1])
    a, b = A[:, :n], B[:, :n]
    shape = float(np.mean(np.sqrt(np.mean(((a - a.mean(0)) - (b - b.mean(0))) ** 2, 0))))
    la = 10 * np.log10(np.mean(10 ** (a / 10), 1))
    lb = 10 * np.log10(np.mean(10 ** (b / 10), 1))
    ltas = float(np.sqrt(np.mean(((la - la.mean()) - (lb - lb.mean())) ** 2)))
    ca, cb = chroma(y), chroma(ref)
    cc = float(ca @ cb / (np.linalg.norm(ca) * np.linalg.norm(cb) + 1e-9))
    lv = float(10 * np.log10(np.mean(y ** 2) + 1e-12) - 10 * np.log10(np.mean(ref ** 2) + 1e-12))
    return {"mel_shape_db": round(shape, 2), "ltas_db": round(ltas, 2), "chroma_cos": round(cc, 3), "level_err_db": round(lv, 1)}


def main():
    # --chord: 지속음 규칙을 끄고 화음 규칙만으로 채워 시험(가짜 빈 구간은 앞뒤가 같은 음으로 이어지기 쉬워 지속음만 시험되므로)
    force = "--chord" in sys.argv
    tag = "_chord" if force else ""
    for sid in [a for a in sys.argv[1:] if not a.startswith("--")]:
        d = OUT / sid
        plan = json.loads((d / "plan.json").read_text(encoding="utf-8"))
        ch = np.load(d / "chroma.npy")
        orig = read(d / "orig.wav")
        res = {}
        for inst in ("strings", "piano", "guitar"):
            stem = read(d / f"{inst}.wav")
            notes = json.loads((d / f"notes_{inst}.json").read_text())
            gaps = plan["inst"][inst]["gaps"]
            fakes = pick_fake(stem, notes, gaps)
            if not fakes:
                print(sid, inst, "no fake gaps")
                continue
            fg = [[g, g + GLEN] for g in fakes]
            # 학습: 가짜 빈 구간 ±1초를 뺀 노트, 진짜 빈 구간도 뺌
            excl = [[a - 1, b + 1] for a, b in fg]
            learn = [n for n in notes if not core.overlaps(n, excl)]
            sampler = core.SelfSampler(inst, stem, learn, gaps)
            hm = core.HarmonicModel(inst, sampler.learn)
            rens = {"A": sampler, "B": hm, "S": core.SineBaseline(inst)}
            if inst in ("strings", "piano"):
                rens["C"] = core.VSCO(inst, VSCO_DIR)
            stem_cut = stem.copy()
            notes_cut = notes
            for a, b in fg:
                stem_cut[:, int(a * SR):int(b * SR)] = 0
                notes_cut = cut_notes(notes_cut, a, b)
            cf = core.ConcatFill(inst, stem_cut, notes_cut, gaps, exclude=fg)
            rows = []
            for a, b in fg:
                fills, info = core.fill_gap(inst, a, b, notes_cut, ch, plan["chroma_hop"], force_chord=force)
                c0, c1 = a - 1.0, b + 1.0
                ctx = stem_cut[:, int(c0 * SR):int(c0 * SR) + int((c1 - c0) * SR)]
                truth = stem[:, int(a * SR):int(b * SR)]
                gw = [[a - c0, b - c0]]
                row = {"gap": [a, b], "rule": info, "methods": {}}
                for k, r in list(rens.items()) + [("A2", cf)]:
                    if k == "A2":
                        y, cinfo = core.render_concat(cf, fills, c0, c1)
                        row["concat"] = cinfo
                    else:
                        y, _ = core.render_notes(r, fills, c0, c1)
                    y = core.follow_level(y[:, :ctx.shape[1]], ctx, gw)
                    seg = y[:, int(1.0 * SR):int(1.0 * SR) + truth.shape[1]]
                    row["methods"][k] = metrics(seg, truth)
                rows.append(row)
                print(sid, inst, a, info["rule"], {k: v.get("chroma_cos") for k, v in row["methods"].items()}, flush=True)
            summ = {}
            for k in rows[0]["methods"]:
                vals = [r["methods"][k] for r in rows if "mel_shape_db" in r["methods"][k]]
                summ[k] = {m: round(float(np.mean([v[m] for v in vals])), 3) for m in ("mel_shape_db", "ltas_db", "chroma_cos", "level_err_db")} if vals else None
                if vals:
                    summ[k]["level_abs_err_db"] = round(float(np.mean([abs(v["level_err_db"]) for v in vals])), 2)
            res[inst] = {"fake_gaps": fg, "summary": summ, "rows": rows}
            print(sid, inst, "SUMMARY", json.dumps(summ), flush=True)
        (d / f"fakegap{tag}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()

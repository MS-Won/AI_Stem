"""시험지 2판(--bleed)에서 '다른 악기 음 가려내기'를 잰다 (12-19 대표 연구 과제 ①).

분리된 피아노를 Transkun으로 채보한 음(est/sep__transkun.mid)마다:
  정답(truth.mid)과 맞으면 '진짜 피아노 음', 아니면 '틀린 음'.
  틀린 음의 종류: 새어 든 다른 악기(bleed.mid의 같은 음 높이가 울리는 중) / 그 옥타브 / 피아노의 배음 / 박 어긋남 / 그 밖
특징(notefeat.py)마다 틀린 음을 얼마나 잘 가려내는지(AUC), 그리고 진짜 음을 1·2·5%만 잃을 때 틀린 음을 몇 % 잡는지.
방법 묶음: 맥락만 / 음색만(피아노 트랙+원곡) / 트랙 비교 / 전부. 문항 하나씩 빼고 학습(leave-one-item-out).

사용: venv_bp/Scripts/python scripts/scorebench/bleed_eval.py <시험지 폴더> [est 이름, 기본 sep__transkun] [--cache]
(--cache: 앞서 만든 bleed_notes.csv의 특징을 다시 씀)
출력: <시험지>/bleed_notes.csv(음마다 특징·정답), bleed_eval.json, 표 출력
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import mir_eval
import numpy as np
import pretty_midi
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from notefeat import note_features  # noqa: E402

CTX = ["unplayable_extreme", "unplayable_cluster", "cluster_span", "gap_up", "gap_down", "gap_out", "nb_1s",
       "vel_rel", "vel", "dur", "pitch", "n_cluster"]
AUD = ["mask_db", "decay_db_s", "drop_db", "rise_ms", "flux_rel", "vib_cents"]
XST = ["other_db"]
CTX_REL = [c for c in CTX if c not in ("pitch", "vel")]  # 절대 음높이·세기 없이(시험지 버릇: 새어 든 멜로디가 늘 위에 있음)
GROUPS = {"맥락만": CTX, "맥락(상대값만)": CTX_REL, "음색만": AUD, "트랙비교만": XST, "음색+트랙비교": AUD + XST,
          "맥락+음색": CTX + AUD, "전부": CTX + AUD + XST, "전부(상대값만)": CTX_REL + AUD + XST}


def midi_notes(path: Path):
    m = pretty_midi.PrettyMIDI(str(path))
    return [(n.start, n.end, n.pitch, n.velocity, inst.name) for inst in m.instruments for n in inst.notes]


def label(est, truth, bleed):
    ref_iv = np.array([[a, max(b, a + 0.01)] for a, b, *_ in truth])
    est_iv = np.array([[a, max(b, a + 0.01)] for a, b, *_ in est])
    hz = lambda xs: np.array([mir_eval.util.midi_to_hz(x[2]) for x in xs])
    match = mir_eval.transcription.match_notes(ref_iv, hz(truth), est_iv, hz(est), onset_tolerance=0.05,
                                               offset_ratio=None)
    tp = {j for _, j in match}
    out = []
    for j, (t0, _, p, *_r) in enumerate(est):
        if j in tp:
            out.append("piano")
            continue
        sounding_b = [b for b in bleed if b[0] - 0.1 <= t0 <= b[1]]
        sounding_t = [t for t in truth if t[0] - 0.05 <= t0 <= t[1]]
        if any(b[2] == p for b in sounding_b):
            out.append("bleed")
        elif any(abs(b[2] - p) in (12, 24) for b in sounding_b):
            out.append("bleed_oct")
        elif any(abs(t[2] - p) <= 0 and abs(t[0] - t0) <= 0.2 for t in truth):
            out.append("timing")
        elif any(p - t[2] in (12, 19, 24, -12) for t in sounding_t):
            out.append("harmonic")
        else:
            out.append("other")
    return out


def budget(scores, y, losses=(0.01, 0.02, 0.05)):
    """진짜 음을 loss 비율만큼만 잃는 문턱에서 잡히는 틀린 음 비율."""
    pos, neg = scores[y == 1], scores[y == 0]
    res = {}
    for l in losses:
        th = np.quantile(neg, 1 - l) if len(neg) else np.inf
        res[f"{int(l * 100)}%"] = float(np.mean(pos > th)) if len(pos) else 0.0
    return res


def main() -> int:
    exam = Path(sys.argv[1])
    args = [a for a in sys.argv if not a.startswith("--")]
    est_name = args[2] if len(args) > 2 else "sep__transkun"
    rows = []
    cache = exam / "bleed_notes.csv"
    if "--cache" in sys.argv and cache.exists():
        with cache.open(encoding="utf-8") as f:
            rows = [{k: (v if k in ("item", "label") else float(v) if v != "" else np.nan) for k, v in r.items()}
                    for r in csv.DictReader(f)]
    for d in [] if rows else sorted(p for p in exam.iterdir() if p.is_dir() and (p / "truth.mid").exists()):
        est_p = d / "est" / f"{est_name}.mid"
        if not est_p.exists() or not (d / "sep_piano.mp3").exists():
            continue
        est = sorted(midi_notes(est_p))
        truth = midi_notes(d / "truth.mid")
        bleed = midi_notes(d / "bleed.mid") if (d / "bleed.mid").exists() else []
        labs = label(est, truth, bleed)
        others = [d / f"sep_{k}.mp3" for k in ("vocals", "strings", "other") if (d / f"sep_{k}.mp3").exists()]
        feats = note_features([n[:4] for n in est], d / "sep_piano.mp3", d / "mix.wav", others)
        for n, lab, f in zip(est, labs, feats):
            rows.append({"item": d.name, "onset": round(n[0], 3), "pitch_midi": n[2], "label": lab, **f})
        print(d.name, "음", len(est), "틀린 음", sum(l != "piano" for l in labs), "lag_ms", round(feats[0]["lag_ms"], 1) if feats else None, flush=True)
    keys = list(rows[0].keys())
    with (exam / "bleed_notes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)

    y = np.array([r["label"] != "piano" for r in rows], dtype=int)
    items = np.array([r["item"] for r in rows])
    kinds = {k: int(sum(r["label"] == k for r in rows)) for k in ("piano", "bleed", "bleed_oct", "timing", "harmonic", "other")}
    print("\n음 수:", len(rows), "종류:", kinds)
    result = {"n": len(rows), "kinds": kinds, "features": {}, "groups": {}}

    print(f"\n{'특징':<20}{'AUC':>6}  방향  {'진짜 음 1%만 잃을 때 잡는 틀린 음':>10}")
    for k in CTX + AUD + XST:
        x = np.array([r.get(k, np.nan) for r in rows], dtype=float)
        ok = ~np.isnan(x)
        if ok.sum() < 10 or len(set(y[ok])) < 2:
            continue
        auc = roc_auc_score(y[ok], x[ok])
        sign = 1 if auc >= 0.5 else -1
        b = budget(sign * x[ok], y[ok])
        result["features"][k] = {"auc": round(max(auc, 1 - auc), 3), "dir": "+" if sign > 0 else "-", **b}
        print(f"{k:<20}{max(auc, 1 - auc):>6.3f}  {'큼' if sign > 0 else '작음':<4}  {b['1%']:>6.2f} / 2% {b['2%']:.2f} / 5% {b['5%']:.2f}")

    # 쉬운 규칙: 못 치는 화음의 바깥 음
    r_play = np.array([r["unplayable_extreme"] for r in rows]) > 0
    tp_loss = float(np.mean(r_play[y == 0])) if (y == 0).any() else 0
    catch = float(np.mean(r_play[y == 1])) if (y == 1).any() else 0
    result["rule_unplayable"] = {"catch": round(catch, 3), "piano_loss": round(tp_loss, 4)}
    print(f"\n규칙 '못 치는 화음의 바깥 음': 틀린 음 {catch:.1%} 잡음, 진짜 음 {tp_loss:.2%} 잃음")

    print(f"\n{'묶음':<14}{'모델':<6}{'AUC':>6}  진짜 음 1% / 2% / 5% 잃을 때 잡는 틀린 음")
    for gname, cols in GROUPS.items():
        cols = [c for c in cols if c in rows[0]]
        if not cols:
            continue
        X = np.array([[r.get(c, np.nan) for c in cols] for r in rows], dtype=float)
        for mname in ("LR", "GB"):
            oof = np.zeros(len(y))
            for it in sorted(set(items)):
                tr, te = items != it, items == it
                if mname == "LR":
                    Xf = X
                    model = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                                          LogisticRegression(max_iter=2000, class_weight="balanced"))
                    model.fit(Xf[tr], y[tr])
                    oof[te] = model.predict_proba(Xf[te])[:, 1]
                else:
                    model = HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.05,
                                                           class_weight="balanced")
                    model.fit(X[tr], y[tr])
                    oof[te] = model.predict_proba(X[te])[:, 1]
            auc = roc_auc_score(y, oof)
            b = budget(oof, y)
            result["groups"][f"{gname}/{mname}"] = {"auc": round(auc, 3), **{k: round(v, 3) for k, v in b.items()}}
            print(f"{gname:<14}{mname:<6}{auc:>6.3f}  {b['1%']:.2f} / {b['2%']:.2f} / {b['5%']:.2f}")
    (exam / "bleed_eval.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

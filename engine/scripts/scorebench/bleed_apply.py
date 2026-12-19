"""시험지 2판에서 배운 '다른 악기 음 가려내기'를 실제 곡 채보에 적용한다 (12-19 연구 과제 ①, 확인용).

학습: <시험지>/bleed_notes.csv(bleed_eval.py가 만든 음별 특징·정답), 맥락(상대값)+음색 특징, 로지스틱 회귀.
문턱: 시험지에서 진짜 피아노 음을 LOSS 비율만 잃는 점(문항 하나씩 빼고 학습한 점수로 정함).
적용: 곡 폴더의 piano_tk.mid(채보), piano_win.wav(분리된 피아노), orig_win.mp3(원곡) →
  flags.json(의심 음 [[시작 초, 음 높이, 색], ...]: 빨강=학습한 판정, 파랑=못 치는 화음 규칙(대표 아이디어), 보라=둘 다),
  piano_clean.mid(빨강·보라를 뺀 채보), piano_rule.mid(파랑·보라를 뺀 채보), flag_report.json

사용: venv_bp/Scripts/python scripts/scorebench/bleed_apply.py <시험지 폴더> <곡 폴더>... [--loss 0.02]
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pretty_midi
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bleed_eval import AUD, CTX_REL  # noqa: E402
from notefeat import note_features  # noqa: E402

COLS = CTX_REL + AUD


def model():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                         LogisticRegression(max_iter=2000, class_weight="balanced"))


def main() -> int:
    argv = list(sys.argv)
    loss = 0.02
    if "--loss" in argv:
        i = argv.index("--loss")
        loss = float(argv[i + 1])
        del argv[i:i + 2]
    exam, songs = Path(argv[1]), [Path(a) for a in argv[2:]]
    with (exam / "bleed_notes.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    X = np.array([[float(r[c]) if r[c] not in ("", "nan") else np.nan for c in COLS] for r in rows])
    y = np.array([r["label"] != "piano" for r in rows], dtype=int)
    items = np.array([r["item"] for r in rows])
    oof = np.zeros(len(y))
    for it in sorted(set(items)):
        m = model().fit(X[items != it], y[items != it])
        oof[items == it] = m.predict_proba(X[items == it])[:, 1]
    th = float(np.quantile(oof[y == 0], 1 - loss))
    catch = float(np.mean(oof[y == 1] > th))
    print(f"시험지: 진짜 음 {loss:.0%} 잃는 문턱 {th:.3f}에서 틀린 음 {catch:.0%} 잡음")
    final = model().fit(X, y)

    for d in songs:
        pm = pretty_midi.PrettyMIDI(str(d / "piano_tk.mid"))
        notes = sorted((n.start, n.end, n.pitch, n.velocity) for i in pm.instruments for n in i.notes)
        feats = note_features(notes, d / "piano_win.wav", d / "orig_win.mp3", [])
        Xs = np.array([[f.get(c, np.nan) for c in COLS] for f in feats], dtype=float)
        score = final.predict_proba(Xs)[:, 1]
        flag = score > th
        rule = np.array([f["unplayable_extreme"] > 0 for f in feats])
        color = {(True, False): "#E03131", (False, True): "#1C7ED6", (True, True): "#9C36B5"}
        (d / "flags.json").write_text(json.dumps([[round(n[0], 4), n[2], color[(bool(a), bool(b))]]
                                                  for n, a, b in zip(notes, flag, rule) if a or b]), encoding="utf-8")
        for name, drop in (("piano_clean.mid", flag), ("piano_rule.mid", rule)):
            pm2 = pretty_midi.PrettyMIDI()
            inst = pretty_midi.Instrument(program=0, name="Piano")
            inst.notes = [pretty_midi.Note(n[3], n[2], n[0], n[1]) for n, x in zip(notes, drop) if not x]
            pm2.instruments.append(inst)
            pm2.write(str(d / name))
        unplay = sum(f["unplayable_cluster"] > 0 for f in feats)
        rep = {"notes": len(notes), "flagged": int(flag.sum()), "loss_budget": loss, "exam_catch": round(catch, 3),
               "threshold": round(th, 4), "unplayable_cluster_notes": int(unplay),
               "unplayable_flagged": int(sum(fl and f["unplayable_cluster"] > 0 for f, fl in zip(feats, flag))),
               "rule_flagged": int(rule.sum()), "both": int((rule & flag).sum()),
               "lag_ms": round(feats[0]["lag_ms"], 1) if feats else None}
        (d / "flag_report.json").write_text(json.dumps(rep, ensure_ascii=False), encoding="utf-8")
        print(d.name, rep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

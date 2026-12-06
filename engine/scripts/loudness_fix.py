"""음량 출렁임 고친 버전 후보 (연구소 2026-12-06). engine/src는 바꾸지 않고 같은 단계를 여기서 바꿔 본다.

    cd engine && .venv/Scripts/python scripts/loudness_fix.py --only s02          # 후보 MR 만들고 지표 비교
    cd engine && .venv/Scripts/python scripts/loudness_fix.py --only s02 --zoom 36:56

입력: listening_batch.py 중간 결과(out/listening/<sNN>/). 잔여 스캔 재분리 보컬은 엔진과 같은 입력(음량 보정 뒤 MR)을
첫 모델로 한 번 분리해 out/listening/<sNN>/resep_vocals.npy 에 캐시한다(GPU, 곡당 약 40초, 한 번에 한 곡).

후보 (지금 엔진 = A):
  L  음량 보정 완화: 상한 6 → 3dB, 램프 0.2 → 1.0초(구간 밖으로 퍼짐: 구간 시작 0.5초 전부터 올라 시작에서 절반),
     3초보다 짧은 합창 구간은 길이 비율만큼 덜 키움, 이웃 보정 구간은 사이를 이어 붙여(1초 이내) 출렁이지 않게.
  R  잔여 감쇄 경계 완화: 1초 이내로 떨어진 감쇄 구간은 이어 붙이고, 페이드 0.1 → 0.3초(구간 밖으로 0.15초 넓힘).
     줄이는 양(0.8)과 찾는 기준(-30dB)은 그대로 → 지우는 보컬은 줄지 않는다(A2 쪽으로 보수적).
  LR 둘 다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrengine.audio_io import SR  # noqa: E402
from mrengine.loudness import _section_gain_db, _span  # noqa: E402
from loudness_pumping import OUT, load_song, retention_curves, stage_events, zoom  # noqa: E402

RES_WIN_S = 0.5
RES_DB = -30.0
REDUCTION = 0.8


def _rms(x):
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if x.size else 0.0


# ---------- 음량 보정 ----------
def gain_env_db(inst, mix, sections, max_gain_db, ramp_s, short_s=0.0, bridge_s=0.0, outward=False):
    n = inst.shape[-1]
    gains = [_section_gain_db(inst, mix, i, sections, max_gain_db) if s.kind == "choir" else 0.0
             for i, s in enumerate(sections)]
    # 짧은 구간은 덜 키운다
    if short_s > 0:
        for i, s in enumerate(sections):
            d = s.end_s - s.start_s
            if d < short_s:
                gains[i] *= d / short_s
    spans = [(*_span(s, n), g) for s, g in zip(sections, gains) if g > 0]
    # 가까운 보정 구간끼리 사이를 작은 쪽 값으로 이어 붙임(사이에서 0으로 떨어졌다 다시 오르는 출렁임 방지)
    if bridge_s > 0 and spans:
        merged = [list(spans[0])]
        for s, e, g in spans[1:]:
            if s - merged[-1][1] <= bridge_s * SR:
                merged.append([merged[-1][1], s, min(g, merged[-1][2])])  # 다리
            merged.append([s, e, g])
        spans = [tuple(x) for x in merged]
    env = np.zeros(n, dtype=np.float64)
    ramp = max(1, int(round(ramp_s * SR)))
    for s, e, g in spans:
        if e <= s:
            continue
        if outward:  # 램프의 가운데를 구간 경계에 둔다
            s2, e2 = max(0, s - ramp // 2), min(n, e + ramp // 2)
        else:
            s2, e2 = s, e
        pos = np.arange(e2 - s2)
        shape = np.minimum(np.minimum(pos / ramp, 1.0), np.minimum((e2 - s2 - pos) / ramp, 1.0))
        env[s2:e2] = np.maximum(env[s2:e2], g * shape)
    return env, gains


def apply_env(x, env_db):
    return (x * (10.0 ** (env_db / 20.0))).astype(np.float32)


# ---------- 잔여 감쇄 ----------
def residual_spans(mr, vocal):
    ref = _rms(mr)
    n = mr.shape[-1]
    win = int(round(RES_WIN_S * SR))
    spans = []
    for s in range(0, n, win):
        e = min(s + win, n)
        lv = 20 * np.log10(max(_rms(vocal[..., s:e]), 1e-12) / ref)
        if lv <= RES_DB:
            continue
        if spans and spans[-1][1] == s:
            spans[-1][1] = e
        else:
            spans.append([s, e])
    return spans


def residual_gain(n, spans, fade_s, merge_s=0.0, widen_s=0.0):
    if merge_s > 0 and spans:
        m = [list(spans[0])]
        for s, e in spans[1:]:
            if s - m[-1][1] <= merge_s * SR:
                m[-1][1] = e
            else:
                m.append([s, e])
        spans = m
    g = np.zeros(n, dtype=np.float32)
    fade = max(1, int(round(fade_s * SR)))
    wd = int(round(widen_s * SR))
    for s, e in spans:
        s, e = max(0, s - wd), min(n, e + wd)
        i = np.arange(e - s)
        g[s:e] = np.maximum(g[s:e], np.minimum(1.0, np.minimum(i / fade, (e - s - i) / fade)) * REDUCTION)
    return g, len(spans)


def resep_vocals(sid, loud):
    p = OUT / sid / "resep_vocals.npy"
    if p.exists():
        return np.load(p)
    from mrengine.separate import DEFAULT_MODELS, MODEL_DIR, AudioSeparatorBackend
    from phase0_batch import _free_memory
    sep = AudioSeparatorBackend(DEFAULT_MODELS[0], MODEL_DIR, OUT / sid / "_work")
    try:
        v = sep.separate(loud).vocals.astype(np.float32)
    finally:
        del sep
        _free_memory()
    np.save(p, v)
    return v


def build(sid):
    mix, voc, stages, secs, gains, name = load_song(sid)
    rest, loud, final = stages["rest"], stages["loud"], stages["final"]
    n = mix.shape[1]
    v = resep_vocals(sid, loud)
    # 엔진 재현 확인: 같은 스캔으로 a_final이 나오는지
    env_a, _ = gain_env_db(rest, mix, secs, 6.0, 0.2)
    spans_a = residual_spans(loud, v)
    g_a, _ = residual_gain(n, spans_a, 0.1)
    repro = loud - g_a * v
    err = 20 * np.log10(_rms(repro - final) / _rms(final) + 1e-12)

    env_l, gains_l = gain_env_db(rest, mix, secs, 3.0, 1.0, short_s=3.0, bridge_s=1.0, outward=True)
    loud_l = apply_env(rest, env_l)
    # 보정 배율이 바뀐 만큼 재분리 보컬도 같은 배율로(재분리를 다시 돌리지 않는 근사)
    v_l = (v * (10.0 ** ((env_l - env_a) / 20.0))).astype(np.float32)

    left = {}
    vsel = np.zeros(n, dtype=bool)
    for sec in secs:
        a_, b_ = _span(sec, n)
        vsel[a_:b_] = True
    mref = _rms(mix[:, vsel])

    def res_engine(mr, vv, key=None):
        g, k = residual_gain(n, residual_spans(mr, vv), 0.1)
        if key:
            left[key] = round(20 * np.log10(_rms(((1 - g) * vv)[:, vsel]) / mref), 2)
        return (mr - g * vv).astype(np.float32), k

    def res_soft(mr, vv, key=None):
        g, k = residual_gain(n, residual_spans(mr, vv), 0.3, merge_s=1.0, widen_s=0.15)
        if key:
            left[key] = round(20 * np.log10(_rms(((1 - g) * vv)[:, vsel]) / mref), 2)
        return (mr - g * vv).astype(np.float32), k

    res_engine(loud, v, "A")

    cand = {}
    cand["R"], kR = res_soft(loud, v, "R")
    cand["L"], kL = res_engine(loud_l, v_l, "L")
    cand["LR"], kLR = res_soft(loud_l, v_l, "LR")
    info = {"sid": sid, "name": name, "repro_err_db": round(err, 1), "gains_A": [round(g, 2) for g in gains if g > 0],
            "gains_L": [round(g, 2) for g in gains_l if g > 0], "res_spans": {"A": len(spans_a), "R": kR, "L": kL, "LR": kLR},
            "left_vocal_db(재분리 보컬 중 감쇄 뒤 남는 양, 보컬 구간, 원곡 대비)": left}
    return mix, voc, stages, secs, cand, v, info


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", required=True)
    ap.add_argument("--zoom", default="")
    ap.add_argument("--keys", default="final|U,LR|U,final|Uhi,LR|Uhi,final|hi,LR|hi")
    args = ap.parse_args(argv)
    for sid in args.only.split(","):
        mix, voc, stages, secs, cand, v, info = build(sid)
        for k, x in cand.items():
            np.save(OUT / sid / f"fix_{k}.npy", x)
        t, R, frac = retention_curves(mix, voc, stages, extra=cand)
        ok = R["mix|L"] > -45.0
        from loudness_pumping import jump, events
        ev = {}
        for k in ["rest", "final", "R", "L", "LR"]:
            ev[k] = {m: len(events(jump(R[f"{k}|{m}"] - R[f"rest|{m}"], ok), 3.0, t)) for m in ["U", "Uhi"]}
            ev[k]["U_at"] = events(jump(R[f"{k}|U"] - R["rest|U"], ok), 3.0, t)[:40]
            ev[k]["over_mix_s"] = round(float(np.sum((R[f"{k}|hi"] > 1.0) & ok) * 0.1), 1)
        info["events_vs_rest(3dB)"] = ev
        # 남은 보컬(A2): 재분리 보컬을 감쇄 뒤 남은 양으로 근사 = (1-g)*v 의 RMS, 합창·보컬 구간
        print(json.dumps(info, ensure_ascii=False), flush=True)
        with open(OUT / "loudness_fix_log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(info, ensure_ascii=False) + "\n")
        if args.zoom:
            a, b = args.zoom.split(":")
            print(zoom(t, R, frac, float(a), float(b), args.keys.split(",")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

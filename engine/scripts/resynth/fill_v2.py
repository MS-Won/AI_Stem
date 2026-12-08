"""11번(원곡에서 뽑은 현악으로 빈 구간 채우기) 볼륨 문제 진단과 해결판 v2 (연구소 2026-12-09, 연구 전용).

v1(r1의 11번): mr + w * (orig_strings - mr_strings), w = 0.12초 코사인 경사. 크기 맞춤·상한 없음.
v2:
  1) 빈 만큼만: STFT 칸마다 |원곡 현악| - |MR 현악| 이 양수인 칸만, 원곡 현악 위상으로 더함(MR에 남은 현악과 이중으로 안 쌓임)
  2) A1 상한: 칸마다 |결과| <= |원곡 믹스|
  3) 경사 0.3초
  4) 음량 중립: 단기 음량(K 가중 400ms, 100ms 간격)이 6번(지금 MR)보다 0.5dB 넘게 커지는 곳은 그 구간 결과 전체를 낮춤
     (MR은 이미 엔진이 합창 구간 음량을 최대 +6dB 복구해 놓은 상태라, 거기에 더하면 커진다)

    cd engine && .venv/Scripts/python scripts/resynth/fill_v2.py diag s00:134 s09:111 s09:29
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.ndimage import minimum_filter1d
from scipy.signal import lfilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ENGINE = HERE.parents[1]
sys.path.insert(0, str(ENGINE / "src"))
import core  # noqa: E402
from core import SR  # noqa: E402
from mrengine.analyze import _biquad_highpass, _biquad_highshelf  # noqa: E402

OUT = ENGINE / "out" / "research" / "resynth"
STEP = 0.1


def read(p):
    x, sr = sf.read(str(p), dtype="float32", always_2d=True)
    return x.T


def mom_lufs(x):
    """단기(모멘터리) 음량: K 가중, 400ms 블록, 100ms 간격. 블록 중심 시각 = i*0.1+0.2초."""
    y = x.astype(np.float64)
    for b, a in (_biquad_highshelf(SR), _biquad_highpass(SR)):
        y = lfilter(b, a, y, axis=1)
    block, step = int(0.4 * SR), int(STEP * SR)
    sq = np.concatenate([np.zeros((y.shape[0], 1)), np.cumsum(y ** 2, axis=1)], axis=1)
    st = np.arange(0, y.shape[1] - block + 1, step)
    z = ((sq[:, st + block] - sq[:, st]) / block).sum(0)
    return -0.691 + 10 * np.log10(z + 1e-12)


def weight(n, gaps, ramp):
    t = np.arange(n) / SR
    w = np.zeros(n, np.float32)
    for gs, ge in gaps:
        a = np.clip((t - (gs - ramp)) / ramp, 0, 1)
        b = np.clip(((ge + ramp) - t) / ramp, 0, 1)
        w = np.maximum(w, np.minimum(a, b))
    return (0.5 - 0.5 * np.cos(np.pi * w)).astype(np.float32)


def fill_v1(mr, mstr, ostr, gaps):
    return mr + weight(mr.shape[1], gaps, 0.12) * (ostr - mstr)


def fill_v2(mr, orig, mstr, ostr, gaps, ramp=0.3, max_up_db=0.5, a1=True, neutral=True, cheap=False):
    """cheap=True: MR 쪽 분리(htdemucs+str5)를 안 하고, 모자람을 |원곡 현악| - |MR 전체| 로 잰다(비용 절반 후보)."""
    nfft, hop = 4096, 1024
    M, w = core.lstft(mr, nfft, hop)
    O, _ = core.lstft(ostr, nfft, hop)
    S = M if cheap else core.lstft(mstr, nfft, hop)[0]
    nfr = M.shape[1]
    wt = weight(mr.shape[1], gaps, ramp)
    wf = wt[np.minimum(np.arange(nfr) * hop, mr.shape[1] - 1)]
    deficit = np.maximum(np.abs(O) - np.abs(S), 0.0)
    D = deficit * np.exp(1j * np.angle(O))
    Y = M + wf[None, :, None] * D
    if a1:
        X, _ = core.lstft(orig, nfft, hop)
        mag = np.abs(Y)
        cap = np.abs(X)
        Y = np.where(mag > cap, Y * (cap / np.maximum(mag, 1e-12)), Y)
    y = core.listft(Y, w, mr.shape[1], nfft, hop)
    # 빈 구간 밖은 MR 그대로(STFT 왕복 오차도 없게)
    y = mr * (1 - wt) + y * wt
    info = {}
    if neutral:
        L6 = mom_lufs(mr)
        for _ in range(3):
            Ly = mom_lufs(y)
            over = np.maximum(Ly - (L6 + max_up_db), 0.0)
            if over.max() < 0.05:
                break
            g_db = -minimum_filter1d(-over, 5)  # 앞뒤 0.2초 최대 초과
            g_db = np.convolve(g_db, np.ones(3) / 3, "same")
            tc = np.arange(len(g_db)) * STEP + 0.2
            g = 10 ** (-np.interp(np.arange(mr.shape[1]) / SR, tc, g_db) / 20)
            y = y * (1 - wt * (1 - g))  # 빈 구간(경사 포함) 안에서만 낮춤
        info["max_over_db"] = round(float(np.max(mom_lufs(y) - (L6 + max_up_db))) + max_up_db, 2)
    if a1:
        # STFT 왕복·경사 섞기에서 생긴 작은 넘침을 한 번 더 깎음(빈 구간 안에서만)
        Y2, w2 = core.lstft(y, nfft, hop)
        X, _ = core.lstft(orig, nfft, hop)
        mag, cap = np.abs(Y2), np.abs(X)
        Y2 = np.where(mag > cap, Y2 * (cap / np.maximum(mag, 1e-12)), Y2)
        y = mr * (1 - wt) + core.listft(Y2, w2, mr.shape[1], nfft, hop) * wt
    # 빈 구간 안 '나머지 소리 낮춤' 양(음량 중립 때문): 결과 - 6번 - 더한 몫 근사 대신, 적용 이득의 평균
    L6b, Lyb = mom_lufs(mr), mom_lufs(y)
    info["mean_dL_db"] = round(float(np.mean((Lyb - L6b)[np.repeat(wt[::int(STEP * SR)][:len(L6b)] > 0.5, 1)])), 2) if np.any(wt > 0.5) else 0.0
    return y.astype(np.float32), info


def gaps_cheap(mr, ostr, ratio_db=-3.0, min_len=0.3, max_len=8.0):
    """MR 분리 없이 빈 구간 찾기: 원곡 현악 에너지 중 MR이 못 덮는 몫(칸별 |O|-|M| 양수)의 비율이
    ratio_db 이상(기본 절반)이고 원곡 현악이 소리 내는 프레임."""
    nfft, hop = 4096, 2205
    M, _ = core.lstft(mr, nfft, hop)
    O, _ = core.lstft(ostr, nfft, hop)
    eo = np.sum(np.abs(O) ** 2, axis=(0, 2)) + 1e-12
    ed = np.sum(np.maximum(np.abs(O) - np.abs(M), 0) ** 2, axis=(0, 2)) + 1e-12
    k = 5
    eo_s = np.convolve(eo, np.ones(k) / k, "same")
    ed_s = np.convolve(ed, np.ones(k) / k, "same")
    odb = 10 * np.log10(eo_s)
    cand = (10 * np.log10(ed_s / eo_s) > ratio_db) & (odb > np.percentile(odb, 99) - 35)
    gaps, i = [], 0
    while i < len(cand):
        if cand[i]:
            j = i
            while j < len(cand) and cand[j]:
                j += 1
            a, b = i * hop / SR, j * hop / SR
            if min_len <= b - a <= max_len:
                gaps.append([round(a, 2), round(b, 2)])
            i = j
        else:
            i += 1
    return gaps


def iou(g1, g2, n=30.0, step=0.01):
    t = np.arange(0, n, step)
    m = lambda g: np.any([(t >= a) & (t < b) for a, b in g], axis=0) if g else np.zeros(len(t), bool)
    a, b = m(g1), m(g2)
    return round(float((a & b).sum() / max((a | b).sum(), 1)), 3)


def gap_report(name, y, mr, orig, gaps, nfft=4096, hop=1024):
    """빈 구간 안팎의 단기 음량 차(6 대비)와 A1 넘침(칸별 |y|>|원곡|)."""
    if not gaps:
        return {"name": name, "no_gaps": True}
    L6, Ly = mom_lufs(mr), mom_lufs(y)
    tc = np.arange(len(L6)) * STEP + 0.2
    ing = np.zeros(len(L6), bool)
    for gs, ge in gaps:
        ing |= (tc >= gs) & (tc <= ge)
    act = L6 > np.max(L6) - 40
    d = (Ly - L6)[ing & act]
    # 이음매 앞뒤 1초 대비 빈 구간 안이 얼마나 튀는가(y 기준)
    jumps = []
    for gs, ge in gaps:
        inn = (tc >= gs) & (tc <= ge)
        nb = ((tc >= gs - 1.0) & (tc < gs - 0.3)) | ((tc > ge + 0.3) & (tc <= ge + 1.0))
        if inn.any() and nb.any():
            jumps.append(float(np.max(Ly[inn]) - np.mean(Ly[nb])) - float(np.max(L6[inn]) - np.mean(L6[nb])))
    Y, _ = core.lstft(y, nfft, hop)
    X, _ = core.lstft(orig, nfft, hop)
    wt = weight(y.shape[1], gaps, 0.0001)
    fr = wt[np.minimum(np.arange(Y.shape[1]) * hop, y.shape[1] - 1)] > 0.5
    a, b = np.abs(Y[:, fr]), np.abs(X[:, fr])
    big = b > np.max(b) * 1e-4
    viol = (a > b * 1.122) & big  # +1dB 넘게
    ex = 20 * np.log10(a[viol] / b[viol]) if viol.any() else np.array([0.0])
    return {"name": name, "dL_mean_db": round(float(np.mean(d)), 2) if d.size else None,
            "dL_max_db": round(float(np.max(d)), 2) if d.size else None,
            "edge_jump_vs6_db_max": round(max(jumps), 2) if jumps else None,
            "a1_viol_frac": round(float(viol.sum() / max(big.sum(), 1)), 4),
            "a1_viol_p95_db": round(float(np.percentile(ex, 95)), 1)}


def diag(args):
    rep = {}
    for arg in args:
        sid, ts = arg.split(":")
        t0 = float(ts)
        d = OUT / sid
        a0, a1 = int(t0 * SR), int((t0 + 30) * SR)
        mr = read(d / "mr.wav")[:, a0:a1]
        orig = read(d / "orig.wav")[:, a0:a1]
        mstr = read(d / "strings.wav")[:, a0:a1]
        ostr = read(d / "orig_strings.wav")[:, a0:a1]
        voc = read(d / "vocals_est.wav")[:, a0:a1]
        plan = json.loads((d / "plan.json").read_text(encoding="utf-8"))
        gaps = [[gs - t0, ge - t0] for gs, ge in plan["inst"]["strings"]["gaps"] if ge > t0 and gs < t0 + 30]
        v1 = fill_v1(mr, mstr, ostr, gaps)
        # 원인 쪼개기
        idx = np.concatenate([np.arange(int(max(0, a) * SR), int(min(30, b) * SR)) for a, b in gaps])
        e = lambda x: round(float(10 * np.log10(np.mean(x[:, idx] ** 2) + 1e-12)), 1)
        # 원곡 현악에 합창이 섞였나: 원곡 현악과 (원곡-MR 추정 보컬)의 상관
        cor = float(np.sum(ostr[:, idx] * voc[:, idx]) / np.sqrt(np.sum(ostr[:, idx] ** 2) * np.sum(voc[:, idx] ** 2) + 1e-12))
        parts = {"mr_db": e(mr), "mr_strings_db": e(mstr), "orig_strings_db": e(ostr), "added_v1_db": e(ostr - mstr),
                 "orig_mix_db": e(orig), "vocal_est_db": e(voc), "corr_origstrings_vocal": round(cor, 3)}
        v2a, _ = fill_v2(mr, orig, mstr, ostr, gaps, neutral=False, a1=False)
        v2b, _ = fill_v2(mr, orig, mstr, ostr, gaps, neutral=False, a1=True)
        v2, info = fill_v2(mr, orig, mstr, ostr, gaps)
        rep[arg] = {"gaps": gaps, "parts": parts, "reports": [
            gap_report("v1(r1 11번)", v1, mr, orig, gaps),
            gap_report("v2-1 빈 만큼만+0.3초", v2a, mr, orig, gaps),
            gap_report("v2-2 +A1 상한", v2b, mr, orig, gaps),
            gap_report("v2 +음량 중립", v2, mr, orig, gaps)], "v2_info": info}
        print(arg, json.dumps(rep[arg], ensure_ascii=False), flush=True)
    (OUT / "fill_v2_diag.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "diag":
        diag(sys.argv[2:])

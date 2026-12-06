"""반복 구간 반주로 합창 구간 채우기 실험(B). 지시서: docs/company/research/2026-12-04-repetition-restore-brief.md

listening_batch.py가 만든 곡별 중간 결과(*.npy, sections.json)를 쓴다. engine/src는 바꾸지 않는다.

    cd engine && .venv/Scripts/python scripts/repetition_fill.py match --src-vr 0.25  # 전곡 반복 후보표(CPU), 엄격. 기본(1.5)=리드 허용
    cd engine && .venv/Scripts/python scripts/repetition_fill.py render --only s18,s17,s02  # B 만들기 + 수치(r1 설정이 기본값)
    cd engine && .venv/Scripts/python scripts/repetition_fill.py round --only s18,s17,s02 --name 2026-12-06-repetition-r1 --per-song 3

방법(지시서 1~4, 연구소 수정 포함):
1. 반복 찾기: 분리된 MR(baseline)의 크로마(2초 평활)로, 합창 구간을 4초 블록으로 나눠 블록마다 앞뒤 2초 문맥까지
   포함한 창이 가장 닮은 '비합창' 위치(lag)를 최대 3개 찾는다(닮음 0.80 미만은 버림).
2. 맞추기: lag를 2kHz 이하 소리 시작(onset) 흐름 상관으로 ±0.23초 안에서 5.8ms 단위로 다듬는다. 상관 0.45 미만은 버림.
3. 채우기: 후보 위치의 MR을 옮겨 붙인 '후보 트랙'(블록 경계 교차 페이드)을 만들고, 합창 구간에서 A(복구 직후)보다
   후보가 큰 칸만 채운다. 크기 = 후보 중앙값(후보 2개 이하는 최솟값), 상한 = 원곡 칸 크기(A1).
   - A2: 후보 칸 중 분리 보컬이 MR의 -6dB 이상인 칸은 버린다. 후보 프레임은 합창 구간이 아니고 원곡이 무음이 아닌 곳.
     보컬/원곡 비 상한(--src-vr)을 0.25(보컬 없는 곳만)로 두면 시험곡 대부분에서 후보가 0이라, r1은 1.5(리드 구간 허용).
   - 위상: 원곡 칸 위상(지시서). 후보 위상(--phase src)은 겹친 프레임끼리 상쇄돼 음량이 오히려 줄었다(12-06 s18).
   - r1은 '얼마나 달라질 수 있나'를 보는 상한 시험: 3dB 문턱·음량 맞추기를 끈다(--deficit-db, --level-match로 켬).
4. 섞기: 채운 칸만 바꾸고(나머지는 A 그대로), 합창 구간 경계 0.1초 램프(엔진 restore와 같은 곡선).
   시간 신호로 돌린 뒤 채운 프레임에서 max(|원곡|, |A|)를 넘는 칸을 두 번 다시 자른다.
그 뒤는 엔진과 같다: 구간 음량 복구 -> 잔여 보컬 스캔 -> A·B를 같은 배율로 피크 처리.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrengine.audio_io import SR, load_audio, write_wav  # noqa: E402
from mrengine.loudness import finalize, restore_section_loudness  # noqa: E402
from mrengine.residual import scan_and_reduce  # noqa: E402
from mrengine.restore import _strength_curve  # noqa: E402
from mrengine.sections import Section, frames_mask  # noqa: E402
from mrengine.separate import DEFAULT_MODELS, MODEL_DIR, AudioSeparatorBackend  # noqa: E402
from mrengine.spectral import HOP, N_FFT, frame_times, istft, stft  # noqa: E402
from listening_batch import MAX_GAIN_DB, OUT, RESIDUAL_DB, load_state, song_list  # noqa: E402
from phase0_batch import _free_memory  # noqa: E402

FPS = SR / HOP
BLOCK_S = 4.0          # 합창 구간을 나누는 블록 길이
CTX_S = 2.0            # 닮음 비교에 붙이는 앞뒤 문맥
TOP_K = 3
NMS_S = 3.0            # 후보끼리 이 거리 안이면 하나만
SIM_MIN = 0.80         # 크로마 창 닮음 하한 (s15에서 같은 후렴끼리 0.8~0.95)
ONSET_MIN = 0.45       # 다듬은 뒤 onset 상관 하한
ALIGN_HOPS = 40        # lag 다듬기 범위(±40 x 5.8ms = ±0.23초; 2초 평활 크로마 lag는 이만큼 흔들린다)
SRC_ELIGIBLE_MIN = 0.9  # 후보 블록 안 '쓸 수 있는 프레임' 비율 하한
SRC_VRATIO_MAX = 0.25  # 후보 프레임의 보컬/원곡 에너지 비 상한(A2)
LEAK_RATIO = 0.5       # 후보 칸 |V| >= 0.5|MR| 이면 버림(A2, -6dB)
DEFICIT = 10 ** (3 / 20)  # 후보가 A보다 3dB 이상 클 때만 채움
LEVEL_MATCH = True     # 블록·대역별로 후보를 A 수준으로 줄이기(끄면 후보 크기 그대로, 원곡 상한만)
INTACT = 0.5           # |A| >= 0.5|M| 이면 '반주가 온전한 칸'(음량 맞추기 기준)
XFADE_S = 0.08
PROJ_ITERS = 2
EPS = 1e-8
F_LO, F_HI = 55.0, 5000.0
N_BANDS = 8


# ---------- 특징 ----------
def _mono_mag(x: np.ndarray) -> np.ndarray:
    return np.abs(stft(x.mean(axis=0, keepdims=True)))[0]  # (freqs, frames)


def features(mag: np.ndarray) -> np.ndarray:
    """프레임별 크로마 (frames, 12), 프레임마다 단위 길이.
    음량·음색 변화에 덜 흔들리게: 프레임 합으로 나눈 크로마 -> 2초 평활 -> 곡 평균 제거 -> 단위 길이.
    (처음 쓴 '크로마+대역 모양, 차원별 표준화'는 반복이 뚜렷한 곡에서도 닮음 0.3~0.5에 그쳐 버렸다.)"""
    freqs = np.fft.rfftfreq(N_FFT, 1 / SR)
    p = mag.astype(np.float64) ** 2
    sel = (freqs >= F_LO) & (freqs <= F_HI)
    pc = np.round(12 * np.log2(freqs[sel] / 440.0)).astype(int) % 12
    ch = np.zeros((12, p.shape[1]))
    np.add.at(ch, pc, p[sel])
    ch /= ch.sum(0, keepdims=True) + 1e-12
    k = int(2 * FPS)
    c = np.cumsum(np.hstack([np.zeros((12, 1)), ch]), axis=1)
    sm = (c[:, k:] - c[:, :-k]) / k
    sm = np.hstack([np.repeat(sm[:, :1], k // 2, axis=1), sm, np.repeat(sm[:, -1:], k - k // 2 - 1, axis=1)])
    sm -= sm.mean(1, keepdims=True)
    sm /= np.linalg.norm(sm, axis=0, keepdims=True) + 1e-9
    return sm.T.astype(np.float32)


def onset_env(x: np.ndarray, hop: int = 256) -> np.ndarray:
    """mono 소리 시작 흐름(hop 256 = 5.8ms), 20ms 평활. 합창이 지운 칸(중고역)에 덜 흔들리게 2kHz 이하만 본다."""
    m = x.mean(axis=0)
    n = 2048
    cnt = 1 + (len(m) - n) // hop
    out = np.empty(cnt, dtype=np.float32)
    win = np.hanning(n)
    kmax = int(2000 * n / SR)
    prev = None
    for lo in range(0, cnt, 4096):  # 메모리를 아끼려고 덩어리로
        hi = min(cnt, lo + 4096)
        idx = np.arange(n)[None, :] + hop * np.arange(lo, hi)[:, None]
        lg = np.log1p(np.abs(np.fft.rfft(m[idx] * win, axis=1))[:, :kmax] * 100)
        if prev is not None:
            lg = np.vstack([prev, lg])
            d = np.maximum(np.diff(lg, axis=0), 0).sum(1)
        else:
            d = np.concatenate([[0.0], np.maximum(np.diff(lg, axis=0), 0).sum(1)])
        out[lo:hi] = d
        prev = lg[-1:]
    k = np.exp(-0.5 * (np.arange(-7, 8) / 3.5) ** 2)
    return np.convolve(out, k / k.sum(), mode="same").astype(np.float32)


def _ncc(a: np.ndarray, b: np.ndarray) -> float:
    a = a - a.mean()
    b = b - b.mean()
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + EPS))


# ---------- 반복 찾기 ----------
def find_candidates(F, choir, eligible, mr, vratio):
    """합창 블록마다 후보 목록. -> [{a,b(프레임), cands:[{lag_samples, sim, onset}]}]"""
    n = len(F)
    blk = int(BLOCK_S * FPS)
    ctx = int(CTX_S * FPS)
    env = onset_env(mr)
    ehop = 256
    blocks = []
    # 합창 프레임을 이어진 덩어리로
    idx = np.flatnonzero(choir)
    if idx.size == 0:
        return blocks
    runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
    elig_c = np.concatenate([[0], np.cumsum(eligible)])
    for run in runs:
        s0, s1 = run[0], run[-1] + 1
        nb = max(1, int(round((s1 - s0) / blk)))
        edges = np.linspace(s0, s1, nb + 1).astype(int)
        for a, b in zip(edges[:-1], edges[1:]):
            wa, wb = max(0, a - ctx), min(n, b + ctx)
            W = F[wa:wb]
            L = wb - wa
            # 모든 시작 위치 j에 대한 창 닮음: sum_t <W[t], F[j+t]> / L  (FFT 상관)
            m = 1 << int(np.ceil(np.log2(n + L)))
            corr = np.fft.irfft(
                (np.fft.rfft(F, m, axis=0) * np.conj(np.fft.rfft(W, m, axis=0))).sum(1), m
            )[: n - L + 1] / L
            off = a - wa  # 창 시작 j -> 블록 시작 j+off
            starts = np.arange(n - L + 1) + off
            ok = (starts + (b - a) <= n) & (starts >= 0)
            frac = np.zeros_like(corr)
            frac[ok] = (elig_c[starts[ok] + (b - a)] - elig_c[starts[ok]]) / (b - a)
            score = np.where(ok & (frac >= SRC_ELIGIBLE_MIN), corr, -1.0)
            # 자기 자리 주변 제외
            score[max(0, wa - L): wb] = -1.0
            cands = []
            rejected_onset: list[float] = []
            order = np.argsort(score)[::-1]
            for j in order:
                if score[j] < SIM_MIN or len(cands) >= TOP_K:
                    break
                src = j + off
                if any(abs(src - c["src_frame"]) < NMS_S * FPS for c in cands):
                    continue
                lag = (src - a) * HOP
                # 다듬기: onset 흐름 상관, ±1.5프레임
                ta, tb = a * HOP // ehop, b * HOP // ehop
                best, best_r = 0, -1.0
                for d in range(-ALIGN_HOPS, ALIGN_HOPS + 1):
                    sa = ta + (lag // ehop) + d
                    if sa < 0 or sa + (tb - ta) > len(env) or tb > len(env):
                        continue
                    r = _ncc(env[ta:tb], env[sa: sa + (tb - ta)])
                    if r > best_r:
                        best, best_r = d, r
                if best_r < ONSET_MIN:
                    rejected_onset.append(float(score[j]))
                    continue
                cands.append({"src_frame": int(src), "lag": int(lag + best * ehop),
                              "sim": float(score[j]), "onset": float(best_r),
                              "src_vratio": float(vratio[src: src + (b - a)].mean())})
            blocks.append({"a": int(a), "b": int(b), "cands": cands, "onset_rejected": len(rejected_onset),
                           "best_sim": float(score.max())})
    return blocks


def build_tracks(blocks, x_list, n):
    """후보 순위별로 원곡 시간축에 옮겨 붙인 트랙. -> [ [track for x in x_list] for rank ], 덮임(샘플)"""
    xf = int(XFADE_S * SR)
    out = []
    for k in range(TOP_K):
        acc = [np.zeros_like(x) for x in x_list]
        w = np.zeros(n, dtype=np.float32)
        for bl in blocks:
            if len(bl["cands"]) <= k:
                continue
            c = bl["cands"][k]
            a, b = bl["a"] * HOP - xf, bl["b"] * HOP + xf
            a, b = max(0, a), min(n, b)
            sa, sb = a + c["lag"], b + c["lag"]
            if sa < 0 or sb > n:
                continue
            ln = b - a
            i = np.arange(ln)
            win = np.minimum(1.0, np.minimum((i + 1) / xf, (ln - i) / xf)).astype(np.float32)
            for acc_x, x in zip(acc, x_list):
                acc_x[:, a:b] += x[:, sa:sb] * win
            w[a:b] += win
        nz = w > 1e-3
        for acc_x in acc:
            acc_x[:, nz] /= w[nz]
        out.append((acc, w))
    return out


# ---------- 채우기 ----------
def fill(mix, a_restore, vocals, baseline, sections, blocks, phase_mode="src"):
    n = mix.shape[1]
    tracks = build_tracks(blocks, [baseline, vocals], n)
    out = a_restore.copy()
    stats = {"filled_bins": 0, "a1_bins_stft": 0, "choir_bins": 0}
    freqs = np.fft.rfftfreq(N_FFT, 1 / SR)
    band_edges = np.geomspace(40, SR / 2, N_BANDS + 1)
    band_of = np.clip(np.searchsorted(band_edges, freqs) - 1, 0, N_BANDS - 1)
    for c in range(mix.shape[0]):
        M = stft(mix[c: c + 1])[0]
        I = stft(a_restore[c: c + 1])[0]
        nf = M.shape[1]
        s = _strength_curve(sections, frame_times(nf), 1.0)
        mags, phs = [], []
        for (acc, w) in tracks:
            C = stft(acc[0][c: c + 1])[0]
            V = stft(acc[1][c: c + 1])[0]
            cov = w[np.minimum(np.arange(nf) * HOP, n - 1)] > 0.99
            valid = cov[None, :] & (np.abs(V) < LEAK_RATIO * np.abs(C))
            mag = np.where(valid, np.abs(C), np.nan)
            # 블록·대역별 음량 맞추기(줄이기만)
            for bl in (blocks if LEVEL_MATCH else []):
                fa, fb = bl["a"], bl["b"]
                Mi, Ii, Ci = np.abs(M[:, fa:fb]), np.abs(I[:, fa:fb]), mag[:, fa:fb]
                intact = (Ii >= INTACT * Mi) & np.isfinite(Ci) & (Ci > EPS)
                g_all = np.nanmedian(np.where(intact, Ii / (Ci + EPS), np.nan)) if intact.sum() > 50 else 1.0
                g_all = 1.0 if not np.isfinite(g_all) else min(1.0, g_all)
                for bd in range(N_BANDS):
                    rows = band_of == bd
                    m_ = intact[rows]
                    if m_.sum() > 30:
                        g = float(np.nanmedian((Ii[rows] / (Ci[rows] + EPS))[m_]))
                        g = min(1.0, g) if np.isfinite(g) else g_all
                    else:
                        g = g_all
                    mag[rows, fa:fb] *= g
            mags.append(mag)
            phs.append(np.angle(C))
        mags = np.stack(mags)  # (K, F, T)
        cnt = np.isfinite(mags).sum(0)
        with np.errstate(all="ignore"):
            med = np.where(cnt >= 3, np.nanmedian(mags, 0), np.nanmin(mags, 0))
        med = np.where(cnt > 0, med, 0.0)
        # 위상: 유효한 후보 중 순위가 가장 높은 것
        best = np.argmax(np.isfinite(mags), axis=0)
        ph_src = np.take_along_axis(np.stack(phs), best[None], 0)[0]
        Mm, Im = np.abs(M), np.abs(I)
        target = np.minimum(med, Mm)  # A1 상한
        do = (s[None, :] > 0) & (cnt > 0) & (target > DEFICIT * Im)
        new_mag = Im + s[None, :] * np.maximum(target - Im, 0.0)
        if phase_mode == "add":
            # 원곡 위상을 쓰면 합창이 주도하는 칸에서 합창이 그대로 들어온다(s18: 채운 블록 재분리 보컬 +16dB).
            # 그래서 A는 그대로 두고, 모자란 만큼만 '옮겨 온 반주'(후보 위상)를 더한다. 더한 결과도 원곡 상한으로 자른다.
            gain = np.clip(1.0 - Im / (target + EPS), 0.0, 1.0) * s[None, :]
            newv = np.where(do, I + gain * target * np.exp(1j * ph_src), I)
        else:
            ph = ph_src if phase_mode == "src" else np.angle(M)
            newv = np.where(do, new_mag * np.exp(1j * ph), I)
        newv *= np.minimum(1.0, Mm / (np.abs(newv) + EPS))
        stats["filled_bins"] += int(do.sum())
        stats["choir_bins"] += int((s > 0).sum() * M.shape[0])  # 합창 프레임 x 주파수 칸
        stats["a1_bins_stft"] += int((np.abs(newv) > Mm * (1 + 1e-4) + 1e-9).sum())
        D = np.where(do, newv - I, 0).astype(np.complex64)
        out[c] = a_restore[c] + istft(D[None], n)[0]
        # 시간 신호로 돌리면 겹친 프레임끼리 섞여 칸 크기가 다시 커질 수 있다(STFT 불일치).
        # 채운 프레임에서 max(|M|, |A|)를 넘는 칸만 다시 자르는 투영을 두 번 한다(A 자체의 초과는 건드리지 않음).
        touched = do.any(axis=0)
        ceil = np.maximum(Mm, Im)
        for _ in range(PROJ_ITERS):
            X = stft(out[c: c + 1])[0]
            X *= np.where(touched[None, :], np.minimum(1.0, ceil / (np.abs(X) + EPS)), 1.0).astype(np.float32)
            D = np.where(touched[None, :], X - I, 0).astype(np.complex64)
            out[c] = a_restore[c] + istft(D[None], n)[0]
    return out.astype(np.float32), stats


# ---------- 수치 ----------
def section_gain_db(x, ref, sections):
    vals = []
    for sec in sections:
        if sec.kind != "choir":
            continue
        a, b = int(sec.start_s * SR), int(sec.end_s * SR)
        ex = float(np.sum(np.square(x[:, a:b], dtype=np.float64)))
        er = float(np.sum(np.square(ref[:, a:b], dtype=np.float64)))
        if er > 0:
            vals.append(10 * np.log10((ex + 1e-12) / er))
    return vals


def a1_new_bins(x, base, mix, sections, tol_db=1.0):
    """채우기가 새로 만든 A1 위반: 시간 신호로 돌린 뒤 합창 프레임에서 |X| > max(|M|, |A|)+tol 인 칸 수.
    (분리 모델 출력 A 자체가 원곡 칸보다 큰 경우가 이미 많아서 |X|>|M|만 세면 A도 수십만 칸이 나온다.)"""
    tot = 0
    for c in range(mix.shape[0]):
        M = np.abs(stft(mix[c: c + 1])[0])
        A = np.abs(stft(base[c: c + 1])[0])
        X = np.abs(stft(x[c: c + 1])[0])
        ch = frames_mask(sections, M.shape[1], {"choir"})
        floor = M.max() * 1e-4
        bad = (X > np.maximum(M, A) * 10 ** (tol_db / 20)) & (M > floor) & ch[None, :]
        tot += int(bad.sum())
    return tot


class CachingSep:
    def __init__(self, sep):
        self.sep, self.name, self.last = sep, sep.name, None

    def separate(self, mix):
        self.last = self.sep.separate(mix)
        return self.last


def choir_vocal_db(vocal, mr, sections):
    """합창 구간에서 재분리 보컬 에너지 / MR 에너지(dB). 클수록 보컬이 많이 남음."""
    mask = np.zeros(mr.shape[1], dtype=bool)
    for sec in sections:
        if sec.kind == "choir":
            mask[int(sec.start_s * SR): int(sec.end_s * SR)] = True
    if not mask.any():
        return float("nan")
    ev = float(np.sum(np.square(vocal[:, mask], dtype=np.float64)))
    em = float(np.sum(np.square(mr[:, mask], dtype=np.float64)))
    return 10 * np.log10((ev + 1e-12) / (em + 1e-12))


# ---------- 명령 ----------
def prepare(sid, path):
    d = OUT / sid
    st, sections = load_state(d)
    mix = load_audio(path)
    base = st["baseline"]
    vocals = st["vocals"]
    Fm = _mono_mag(base)
    F = features(Fm)
    nfr = F.shape[0]
    pv = (_mono_mag(vocals) ** 2).sum(0)
    pm = (_mono_mag(mix) ** 2).sum(0) + 1e-12
    vr = pv / pm
    choir = frames_mask(sections, nfr, {"choir"})
    em = (_mono_mag(mix) ** 2).sum(0)
    loud = em > em.max() * 1e-4  # 원곡이 거의 무음인 프레임(끝·쉼)은 재료로 쓰지 않는다
    eligible = ~choir & (vr < SRC_VRATIO_MAX) & loud
    blocks = find_candidates(F, choir, eligible, base, vr)
    return d, st, sections, mix, blocks, vr


def summarize(sid, path, sections, blocks):
    ch = [s for s in sections if s.kind == "choir"]
    tot = sum(s.end_s - s.start_s for s in ch)
    nb = len(blocks)
    got = sum(1 for b in blocks if b["cands"])
    got2 = sum(1 for b in blocks if len(b["cands"]) >= 2)
    sims = [b["cands"][0]["sim"] for b in blocks if b["cands"]]
    sim_only = sum(1 for b in blocks if b["cands"] or b.get("onset_rejected"))
    return {"id": sid, "file": path.name, "choir_n": len(ch), "choir_s": round(tot, 1),
            "blocks": nb, "with_cand": got, "sim_ok_any": sim_only, "with_2cand": got2,
            "cover": round(got / nb, 2) if nb else 0.0,
            "best_sim_med": round(float(np.median([b["best_sim"] for b in blocks])), 2) if blocks else None,
            "sim_med": round(float(np.median(sims)), 3) if sims else None,
            "choir_spans": [(round(s.start_s, 1), round(s.end_s, 1)) for s in ch]}


def cmd_match(items, tag=""):
    rows = []
    for sid, path in items:
        if not (OUT / sid / "sections.json").exists():
            print(f"{sid}: state 없음(건너뜀)", flush=True)
            continue
        d, st, sections, mix, blocks, vr = prepare(sid, path)
        (d / f"blocks{tag}.json").write_text(json.dumps(blocks), encoding="utf-8")
        r = summarize(sid, path, sections, blocks)
        rows.append(r)
        print(json.dumps({k: v for k, v in r.items() if k != "choir_spans"}, ensure_ascii=False), flush=True)
    (OUT / f"match_summary{tag}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


def _span_gain(x, ref, spans, band=None):
    vals = []
    for a, b in spans:
        if band is None:
            ex = float(np.sum(np.square(x[:, a:b], dtype=np.float64)))
            er = float(np.sum(np.square(ref[:, a:b], dtype=np.float64)))
        else:
            f = np.fft.rfftfreq(N_FFT, 1 / SR)
            sel = (f >= band[0]) & (f <= band[1])
            ex = float(sum((np.abs(stft(x[c: c + 1, a:b])[0][sel]) ** 2).sum() for c in range(x.shape[0])))
            er = float(sum((np.abs(stft(ref[c: c + 1, a:b])[0][sel]) ** 2).sum() for c in range(x.shape[0])))
        if er > 0:
            vals.append(10 * np.log10((ex + 1e-12) / er))
    return round(float(np.median(vals)), 2) if vals else None


def _span_vocal(voc, mr, spans):
    """채운 블록에서 재분리 보컬 / MR 에너지(dB). A와 B 차이가 채우기가 끌고 온 보컬(A2)의 참고값."""
    if not spans:
        return None
    ev = sum(float(np.sum(np.square(voc[:, a:b], dtype=np.float64))) for a, b in spans)
    em = sum(float(np.sum(np.square(mr[:, a:b], dtype=np.float64))) for a, b in spans)
    return round(10 * np.log10((ev + 1e-12) / (em + 1e-12)), 2)


def cmd_render(items, phase_mode):
    sep = None
    rows = []
    for sid, path in items:
        t0 = time.perf_counter()
        d, st, sections, mix, blocks, vr = prepare(sid, path)
        a_restore = st["a_restore"]
        b_fill, fst = fill(mix, a_restore, st["vocals"], st["baseline"], sections, blocks, phase_mode)
        a_l, _ = restore_section_loudness(a_restore, mix, sections, MAX_GAIN_DB)
        b_l, _ = restore_section_loudness(b_fill, mix, sections, MAX_GAIN_DB)
        if sep is None:
            sep = CachingSep(AudioSeparatorBackend(DEFAULT_MODELS[0], MODEL_DIR, d / "_work"))
        a_f, a_sp = scan_and_reduce(a_l, sep, RESIDUAL_DB)
        a_voc = sep.last.vocals
        b_f, b_sp = scan_and_reduce(b_l, sep, RESIDUAL_DB)
        b_voc = sep.last.vocals
        both = finalize(np.concatenate([a_f, b_f], axis=0))
        a_out, b_out = both[: a_f.shape[0]], both[a_f.shape[0]:]
        tag = ""
        write_wav(d / f"AB_A{tag}.wav", a_out)
        write_wav(d / f"AB_B{tag}.wav", b_out)
        np.save(d / f"b_fill{tag}.npy", b_fill)
        pre = section_gain_db(b_fill, a_restore, sections)
        post = section_gain_db(b_f, a_f, sections)
        fb = [(bl["a"] * HOP, bl["b"] * HOP) for bl in blocks if bl["cands"]]
        r = {"id": sid, "phase": phase_mode, "deficit": DEFICIT, "level_match": LEVEL_MATCH,
             "src_vr": SRC_VRATIO_MAX, "filled_blocks": len(fb), "blocks": len(blocks),
             "filled_block_gain_db_med": _span_gain(b_fill, a_restore, fb),
             "filled_block_gain_300_4k_db_med": _span_gain(b_fill, a_restore, fb, band=(300, 4000)),
             "filled_block_vocal_db_A": _span_vocal(a_voc, a_f, fb),
             "filled_block_vocal_db_B": _span_vocal(b_voc, b_f, fb),
             "choir_gain_db_pre_med": round(float(np.median(pre)), 2) if pre else None,
             "choir_gain_db_pre_max": round(float(np.max(pre)), 2) if pre else None,
             "choir_gain_db_final_med": round(float(np.median(post)), 2) if post else None,
             "filled_frac": round(fst["filled_bins"] / max(1, fst["choir_bins"]), 4),
             "a1_stft": fst["a1_bins_stft"],
             "a1_new_bins_roundtrip": a1_new_bins(b_fill, a_restore, mix, sections),
             "choir_vocal_db_A": round(choir_vocal_db(a_voc, a_f, sections), 2),
             "choir_vocal_db_B": round(choir_vocal_db(b_voc, b_f, sections), 2),
             "residual_spans_A": len(a_sp), "residual_spans_B": len(b_sp),
             "per_section_pre_db": [round(v, 2) for v in pre],
             "elapsed_s": round(time.perf_counter() - t0, 1)}
        rows.append(r)
        (d / f"render{tag}.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
        print(json.dumps({k: v for k, v in r.items() if k != "per_section_pre_db"}), flush=True)
        _free_memory()
    return rows


def _mmss(t):
    t = max(0, int(round(t)))
    return f"{t // 60}:{t % 60:02d}"


def cmd_round(items, name, per_song, clip_s, seed):
    rdir = ROOT / "listening" / "rounds" / name
    cdir = rdir / "clips"
    cdir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    key = []
    lines = []
    for si, (sid, path) in enumerate(items, 1):
        d = OUT / sid
        _, sections = load_state(d)
        st, _ = load_state(d)
        b_fill = np.load(d / "b_fill.npy")
        a_restore = st["a_restore"]
        diff = np.sqrt(np.mean(np.square(b_fill - a_restore, dtype=np.float64), axis=0))
        # 1초 창별 채움 양 -> 합창 구간에서 채움이 큰 곳 위주로 고른다(겹치지 않게)
        w = SR
        e = diff[: len(diff) // w * w].reshape(-1, w).mean(1)
        picked = []
        for k in np.argsort(e)[::-1]:
            c = k + 0.5
            if e[k] <= 0 or len(picked) >= per_song:
                break
            if any(abs(c - p) < clip_s for p in picked):
                continue
            picked.append(c)
        picked.sort()
        A = load_audio(d / "AB_A.wav")
        B = load_audio(d / "AB_B.wav")
        n = A.shape[1]
        for ci, c in enumerate(picked, 1):
            s0 = max(0.0, c - clip_s * 0.6)
            s1 = min(n / SR, s0 + clip_s)
            a, b = int(s0 * SR), int(s1 * SR)
            first_is_b = rng.random() < 0.5
            pair = [("X", B if first_is_b else A), ("Y", A if first_is_b else B)]
            for lab, src in pair:
                seg = src[:, a:b].copy()
                f = int(0.02 * SR)
                seg[:, :f] *= np.linspace(0, 1, f)
                seg[:, -f:] *= np.linspace(1, 0, f)
                write_wav(cdir / f"{si:02d}-{ci}_{lab}.wav", seg)
            key.append({"clip": f"{si:02d}-{ci}", "song": sid, "X": "B" if first_is_b else "A",
                        "start": _mmss(s0), "end": _mmss(s1)})
            lines.append((si, ci, sid, path.name, _mmss(s0), _mmss(s1), _mmss(c)))
    (OUT / f"{name}_key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    write_task(rdir, name, lines, clip_s)
    return lines, rdir


def write_task(rdir, name, lines, clip_s):
    rows = []
    for si, ci, sid, fname, s0, s1, c in lines:
        rows.append(f"| {si:02d}-{ci} | `{fname}` | {s0}~{s1} (핵심 {c}) | `{si:02d}-{ci}_X.wav` / `{si:02d}-{ci}_Y.wav` | | |")
    n = len(lines)
    txt = f"""# 청취 라운드 {name}

연구: 반복 구간 반주로 합창 구간 채우기(`docs/company/research/2026-12-04-repetition-restore-brief.md`), 첫 라운드(3일째 중간 판정용).
예상 시간: {n}쌍 x {int(clip_s)}초 x 2 = 약 {round(n * clip_s * 2 / 60)}분 + 다시 듣기 = 10분 이내.

## 듣는 법
1. 폴더 `listening/rounds/{name}/clips/`를 연다(이 PC에만 있음, 커밋 안 됨).
2. 번호마다 `_X.wav`를 듣고 바로 `_Y.wav`를 듣는다. X/Y 중 하나는 지금 엔진, 하나는 새 방식이다(구간마다 무작위, 정답은 판정 후 공개).
3. **같은 헤드폰·같은 음량**으로. 합창이 나오는 동안 반주가 더 꽉 차게 들리는지, 이상한 소리(울림·겹침·박자 어긋남·노랫소리 남음)가 있는지 본다.
4. 판정은 셋 중 하나: `X 확실히 나음` / `비슷함` / `Y 확실히 나음`. 메모는 짧게(예: `0:07 Y 박자 겹침`). 채팅으로 말하면 연구소가 `verdict.md`에 적는다.

시각은 원곡 기준(mm:ss). '핵심'은 새 방식이 가장 많이 바뀐 1초(클립 시작 후 약 9초). 클립 안 시각으로 말해도 된다.
특히 **노랫소리(리드 보컬)가 새로 들리는 쪽**이 있으면 꼭 메모해 달라.

| 번호 | 곡 | 원곡 구간 | 파일 | 판정 | 메모 |
|---|---|---|---|---|---|
""" + "\n".join(rows) + """

## 이 라운드로 정하는 것
- 전부 `비슷함`이면: 이 방향(반복 채우기)은 접자고 보고한다(기획실 3일째 중간 판정 기준).
- 한 곡이라도 새 방식이 `확실히 나음`이면: 그 곡 구간을 늘려 2라운드.
"""
    (rdir / "task.md").write_text(txt, encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["match", "render", "round"])
    ap.add_argument("--only", default="")
    ap.add_argument("--phase", choices=["src", "mix", "add"], default="add",
                    help="add=A에 모자란 만큼 옮겨 온 반주를 더함(기본), mix=원곡 칸 위상(지시서; 합창이 새어 들어옴, s18 +16dB), src=후보 위상으로 바꿔 넣기(상쇄돼 작아짐)")
    ap.add_argument("--deficit-db", type=float, default=0.0, help="후보가 A보다 이 dB 이상 클 때만 채움(r1: 0)")
    ap.add_argument("--level-match", action="store_true", help="후보를 블록·대역별로 A 수준까지 줄이기(r1: 끔)")
    ap.add_argument("--name", default="")
    ap.add_argument("--per-song", type=int, default=4)
    ap.add_argument("--clip-s", type=float, default=15.0)
    ap.add_argument("--seed", type=int, default=1206)
    ap.add_argument("--src-vr", type=float, default=1.5,
                    help="재료 프레임 보컬/원곡 에너지 비 상한. 0.25=보컬 없는 곳만(엄격, 후보가 거의 0), 기본 1.5=리드 구간도 허용(칸별 누출 차단에 맡김)")
    args = ap.parse_args(argv)
    globals()["SRC_VRATIO_MAX"] = args.src_vr
    globals()["DEFICIT"] = 10 ** (args.deficit_db / 20)
    globals()["LEVEL_MATCH"] = args.level_match
    items = song_list()
    order = [x.strip() for x in args.only.split(",") if x.strip()]
    if order:
        m = dict(items)
        items = [(s, m[s]) for s in order]
    if args.cmd == "match":
        cmd_match(items, "" if args.src_vr == 0.25 else f"_vr{args.src_vr:g}")  # 0.25=엄격(match_summary.json)
    elif args.cmd == "render":
        cmd_render(items, args.phase)  # 결과: out/listening/<id>/AB_A.wav, AB_B.wav, render.json
    else:
        lines, rdir = cmd_round(items, args.name, args.per_song, args.clip_s, args.seed)
        for ln in lines:
            print(ln)
        print(rdir)


if __name__ == "__main__":
    raise SystemExit(main())

"""같은 곡 샘플로 분리 때 깎인 악기 되살리기 (연구소 2026-12-07~10, 대표 지시).

원칙(이 연구 한정, 대표 결정 12-07): 같은 곡 안에서 얻은 소리(샘플, 기본음)를 바탕으로 만드는 것까지 허용.
외부 샘플·가상악기·생성 AI 금지. A2(보컬 누출 늘리지 않음)는 그대로 — 샘플 재료는 보컬 없는 구간에서만 뽑는다.

    cd engine
    .venv/Scripts/python scripts/sample_restore_prep.py s02 s07 ...   # htdemucs (원곡, 지금 MR)
    .venv/Scripts/python scripts/sample_restore.py drums  s02 43 52     # 갈래 1
    .venv/Scripts/python scripts/sample_restore.py bass   s07 113 120   # 갈래 2
    .venv/Scripts/python scripts/sample_restore.py melody s02 43 52     # 갈래 3

결과: out/research/sample_restore/<sid>/<갈래>_<t0>_<t1>/{now,restored,mix}.npy, metrics.json
'지금 엔진' = out/listening/<sid>/a_final.npy (listening_batch.py, 피크 처리 전, 원곡과 같은 배율).
engine/src는 바꾸지 않는다.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt, stft as _stft, istft as _istft

ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sample_restore_prep import LISTEN, OUT, load_cached, load_mix  # noqa: E402

SR = 44100
BANDS = {"sub": (30, 120), "bass": (120, 250), "mid": (250, 2000), "up": (2000, 6000), "hi": (6000, 16000)}


# ---------------- 공통 ----------------
def load_song(sid: str) -> dict:
    d = {"mix": load_mix(sid), "now": load_cached(sid, "a_final"),
         "voc": load_cached(sid, "vocals")}
    for tag in ("mix_demucs", "mr_demucs"):
        p = OUT / sid / tag
        if (p / "_done").exists():
            d[tag] = {s: np.load(p / f"{s}.npy") for s in ("drums", "bass", "other", "vocals")}
    return d


def frame_rms(x: np.ndarray, hop: int = 1024, win: int = 2048) -> np.ndarray:
    m = x.mean(0) if x.ndim == 2 else x
    n = 1 + max(0, len(m) - win) // hop
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    return np.sqrt(np.mean(m[idx].astype(np.float64) ** 2, axis=1) + 1e-12)


def vocal_ratio_db(voc: np.ndarray, mix: np.ndarray, hop: int = 1024) -> np.ndarray:
    """프레임마다 분리 보컬/원곡 에너지(dB). -20 이하면 '보컬 없음'으로 본다."""
    return 20 * np.log10(frame_rms(voc, hop) / (frame_rms(mix, hop) + 1e-9) + 1e-9)


def band_energy_db(x: np.ndarray, lo: float, hi: float) -> float:
    f, _, z = _stft(x.mean(0) if x.ndim == 2 else x, fs=SR, nperseg=4096, noverlap=3072)
    k = (f >= lo) & (f < hi)
    return float(10 * np.log10(np.mean(np.abs(z[k]) ** 2) + 1e-20))


def band_table(x: np.ndarray, ref: np.ndarray) -> dict:
    return {b: round(band_energy_db(x, *r) - band_energy_db(ref, *r), 2) for b, r in BANDS.items()}


def lowband_jumps(x: np.ndarray, lo=30, hi=250) -> int:
    """1차 연구 정의: 0.4초 창·0.1초 간격 저역(30~250Hz) 음량이 0.4초 사이 3dB 넘게 바뀐 횟수."""
    sos = butter(4, [lo, hi], btype="band", fs=SR, output="sos")
    y = sosfiltfilt(sos, x.mean(0))
    w, h = int(0.4 * SR), int(0.1 * SR)
    e = np.array([10 * np.log10(np.mean(y[i:i + w] ** 2) + 1e-12) for i in range(0, len(y) - w, h)])
    return int(np.sum(np.abs(e[4:] - e[:-4]) > 3.0))  # 0.4초 사이 변화(1차 정의와 같음)


def click_score(delta: np.ndarray, out: np.ndarray, at: list[int]) -> dict:
    """이어 붙인 자리의 클릭: 더한 신호(delta)의 8kHz 위 성분이 이음매 ±2ms에서 출력의 같은 대역 국소 레벨보다
    얼마나 튀는지(dB). +6dB 넘는 이음매 수를 센다."""
    sos = butter(4, 8000, btype="high", fs=SR, output="sos")
    dh = sosfiltfilt(sos, delta.mean(0))
    oh = sosfiltfilt(sos, out.mean(0))
    r, w2 = [], int(0.002 * SR)
    for a in at:
        if a - 2000 < 0 or a + 2000 > len(dh):
            continue
        pk = np.max(np.abs(dh[a - w2:a + w2]))
        loc = np.sqrt(np.mean(oh[a - 2000:a + 2000] ** 2)) + 1e-9
        r.append(20 * np.log10(pk / loc + 1e-12))
    r = np.array(r) if r else np.zeros(1)
    return {"n": len(at), "over6db": int(np.sum(r > 6)), "max_db": round(float(r.max()), 1),
            "med_db": round(float(np.median(r)), 1)}


_KIM = None


def resep_vocals(x: np.ndarray) -> np.ndarray:
    """엔진 잔여 스캔과 같은 Kim 모델로 다시 분리한 보컬(누출 측정)."""
    global _KIM
    if _KIM is None:
        from audio_separator.separator import Separator
        from mrengine.separate import MODEL_DIR, AudioSeparatorBackend
        w = OUT / "_work_resep"
        w.mkdir(parents=True, exist_ok=True)
        raw = Separator(model_file_dir=str(MODEL_DIR), output_dir=str(w), output_format="WAV",
                        normalization_threshold=1.0, sample_rate=SR, log_level=30)
        raw._model_checksums = {}  # 운영 모델을 지우지 않게
        raw.load_model("vocals_mel_band_roformer.ckpt")
        _KIM = AudioSeparatorBackend("vocals_mel_band_roformer.ckpt", MODEL_DIR, w, _sep=raw)
    return _KIM.separate(x).vocals


def leak_db(cand: np.ndarray, mix: np.ndarray, voc_mask: np.ndarray) -> dict:
    """남은 보컬: cand를 Kim으로 다시 분리 -> 보컬 있는 프레임에서 원곡 대비 dB(전체, 대역별)."""
    v = resep_vocals(cand)
    hop = 1024
    fr = frame_rms(v, hop)
    fm = frame_rms(mix, hop)
    n = min(len(fr), len(voc_mask))
    m = voc_mask[:n]
    if m.sum() < 5:
        m = np.ones(n, bool)
    tot = float(20 * np.log10(np.sqrt(np.mean(fr[:n][m] ** 2)) / np.sqrt(np.mean(fm[:n][m] ** 2)) + 1e-12))
    out = {"all": round(tot, 1)}
    for b in ("bass", "mid", "up"):
        out[b] = round(band_energy_db(v, *BANDS[b]) - band_energy_db(mix, *BANDS[b]), 1)
    return out


def save_case(case: Path, mix, now, restored, info: dict, splices: list[int] | None = None, leak=True):
    case.mkdir(parents=True, exist_ok=True)
    for k, v in {"mix": mix, "now": now, "restored": restored}.items():
        np.save(case / f"{k}.npy", v.astype(np.float32))
    vr = vocal_ratio_db(info.pop("_voc"), mix)
    vmask = vr > -20
    m = {"bands_now_vs_mix": band_table(now, mix), "bands_restored_vs_mix": band_table(restored, mix),
         "lowjumps": {"mix": lowband_jumps(mix), "now": lowband_jumps(now), "restored": lowband_jumps(restored)},
         "peak_restored_over_mix_db": round(20 * np.log10(np.abs(restored).max() / np.abs(mix).max()), 2)}
    if splices is not None:
        m["clicks"] = click_score(restored - now, restored, splices)
    if leak:
        m["leak_now"] = leak_db(now, mix, vmask)
        m["leak_restored"] = leak_db(restored, mix, vmask)
    m.update(info)
    (case / "metrics.json").write_text(json.dumps(m, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(json.dumps({k: v for k, v in m.items() if k != "hits"}, ensure_ascii=False, default=float), flush=True)
    return m


# ---------------- 갈래 1: 드럼 ----------------
DRUM_BANDS = [(20, 150), (150, 500), (500, 2000), (2000, 6000), (6000, 16000)]


def _bandvec(x: np.ndarray) -> np.ndarray:
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)), n=8192)) ** 2
    f = np.fft.rfftfreq(8192, 1 / SR)
    return np.array([X[(f >= lo) & (f < hi)].sum() for lo, hi in DRUM_BANDS]) + 1e-12


def drum_hits(dmix: np.ndarray):
    import librosa
    mono = dmix.mean(0)
    on = librosa.onset.onset_detect(y=mono, sr=SR, hop_length=256, backtrack=True, units="samples",
                                    delta=0.07, wait=8)
    return np.asarray(on, int)


def run_drums(sid: str, t0: float, t1: float, k: int = 4, clean_db: float = -22.0, deficit_db: float = -3.0,
              max_gain_db: float = 12.0, tag: str = "") -> dict:
    """원곡 드럼 스템(htdemucs)에서 타격 위치·종류를 찾고, 보컬 없는 구간의 깨끗한 타격으로
    합창 구간에서 약해진 타격을 보강한다. 세기는 원곡 드럼 스템의 타격 에너지에 맞춘다(모자란 만큼만 더함)."""
    from sklearn.cluster import KMeans
    S = load_song(sid)
    mix, now, voc = S["mix"], S["now"], S["voc"]
    dmix, dmr = S["mix_demucs"]["drums"], S["mr_demucs"]["drums"]
    n = mix.shape[1]
    vr = vocal_ratio_db(voc, mix)
    on = drum_hits(dmix)
    ends = np.append(on[1:], n)
    L = (np.minimum(ends - on, int(0.30 * SR))).astype(int)
    ok = L > int(0.04 * SR)
    on, L = on[ok], L[ok]
    pre = int(0.003 * SR)
    feats, emix, emr, clean = [], [], [], []
    for a, l in zip(on, L):
        s0, s1 = max(0, a - pre), min(n, a + l)
        bm = _bandvec(dmix[:, s0:s1].mean(0))
        br = _bandvec(dmr[:, s0:s1].mean(0))
        feats.append(np.log10(bm / bm.sum()))
        emix.append(bm.sum())
        emr.append(br.sum())
        f0, f1 = s0 // 1024, min(len(vr) - 1, s1 // 1024 + 1)
        clean.append(vr[f0:f1 + 1].max() < clean_db)
    feats, emix, emr, clean = map(np.asarray, (feats, emix, emr, clean))
    loud = 10 * np.log10(emix / np.median(emix))
    valid = loud > -15  # 너무 약한 onset(잔향, 잡음)은 버림
    km = KMeans(n_clusters=k, n_init=10, random_state=0).fit(feats[valid])
    lab = np.full(len(on), -1)
    lab[valid] = km.labels_
    names = {}
    for c in range(k):
        cen = km.cluster_centers_[c]
        names[c] = ["kick", "low", "snare/mid", "upper", "hat"][int(np.argmax(cen))] + f"#{c}"
    deficit = 10 * np.log10(emr / emix)
    # 샘플 창고: 보컬 없는 구간 + MR 드럼이 원곡과 같은(깎이지 않은) 타격 + 충분히 큰 타격
    bank = {c: [i for i in range(len(on)) if lab[i] == c and clean[i] and deficit[i] > -1.5 and loud[i] > -10]
            for c in range(k)}
    i0, i1 = int(t0 * SR), int(t1 * SR)
    seg = (on >= i0) & (on < i1) & valid
    add = np.zeros_like(now)
    splices, used, rows = [], 0, []
    rot = {c: 0 for c in range(k)}
    for i in np.where(seg)[0]:
        c = lab[i]
        if deficit[i] > deficit_db or not bank[c]:
            rows.append(dict(t=round(on[i] / SR, 3), kind=names.get(c), deficit=round(float(deficit[i]), 1),
                             used=False, bank=len(bank.get(c, []))))
            continue
        # 같은 종류에서 대역 모양이 가장 가까운 3개를 돌려 가며 씀(기관총 소리 방지)
        cand = sorted(bank[c], key=lambda j: np.sum((feats[j] - feats[i]) ** 2))[:3]
        j = cand[rot[c] % len(cand)]
        rot[c] += 1
        a, l = on[i], L[i]
        b, lb = on[j], L[j]
        ln = min(l, lb)
        smp = dmix[:, max(0, b - pre):b + ln].copy()
        tgt = dmix[:, max(0, a - pre):a + ln]
        # 시간 맞춤: 원곡 드럼 스템 타격과 ±5ms 상관
        best, lag = -1e9, 0
        m1 = tgt.mean(0)[: int(0.05 * SR)]
        for d in range(-220, 221, 2):
            s = np.roll(smp.mean(0), d)[: len(m1)]
            v = float(np.dot(s, m1))
            if v > best:
                best, lag = v, d
        smp = np.roll(smp, lag, axis=1)
        # 페이드: 앞 1ms, 뒤 30%
        w = np.ones(smp.shape[1])
        fi = int(0.001 * SR)
        w[:fi] = np.linspace(0, 1, fi)
        fo = max(1, int(0.3 * smp.shape[1]))
        w[-fo:] = np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
        smp *= w
        # 세기: 모자란 에너지만큼만(원곡 드럼 - 지금 MR 드럼)
        # 원곡 드럼 스템에 합창이 섞여 타격이 부풀려 보일 수 있어, 결과 세기는 같은 종류 깨끗한 타격의 최댓값을 넘지 않게
        e_cap = max(emix[j2] for j2 in bank[c])
        e_add = max(0.0, min(emix[i], e_cap) - emr[i])
        e_s = _bandvec(smp.mean(0)).sum()
        g = min(np.sqrt(e_add / e_s), 10 ** (max_gain_db / 20))
        s0 = max(0, a - pre)
        add[:, s0:s0 + smp.shape[1]] += g * smp[:, : n - s0]
        splices += [s0, s0 + smp.shape[1]]
        used += 1
        rows.append(dict(t=round(a / SR, 3), kind=names[c], deficit=round(float(deficit[i]), 1), used=True,
                         src=round(b / SR, 3), gain_db=round(20 * np.log10(g + 1e-9), 1), lag=lag))
    pad = int(1.0 * SR)
    c0, c1 = max(0, i0 - pad), min(n, i1 + pad)
    restored = now + add
    # 대역별: 드럼 스템 기준 타격 에너지 회복(구간 안)
    segi = np.where(seg)[0]
    e_after = []
    for i in segi:
        s0, s1 = max(0, on[i] - pre), on[i] + L[i]
        e_after.append(_bandvec((dmr[:, s0:s1] + add[:, s0:s1]).mean(0)).sum())
    info = dict(branch="drums", sid=sid, t0=t0, t1=t1, hits_in_seg=int(seg.sum()), hits_used=used,
                bank_sizes={names[c]: len(v) for c, v in bank.items()},
                clean_hits_total=int(clean.sum()), hits_total=int(len(on)),
                hit_deficit_db_med_now=round(float(np.median(deficit[segi])), 1) if len(segi) else None,
                hit_deficit_db_med_restored=round(float(np.median(10 * np.log10(np.array(e_after) / emix[segi]))), 1)
                if len(segi) else None,
                hits=rows, _voc=voc[:, c0:c1])
    case = OUT / sid / f"drums_{int(t0)}_{int(t1)}"
    return save_case(case, mix[:, c0:c1], now[:, c0:c1], restored[:, c0:c1], info,
                     splices=[s - c0 for s in splices if c0 <= s < c1])


# ---------------- 갈래 2: 베이스 배음 ----------------
B_NFFT, B_HOP = 8192, 512
B_FS = 2000  # f0 추적용 다운샘플


def bass_f0(sid: str, bass: np.ndarray):
    """원곡 베이스 스템(htdemucs)으로 f0 추적(pyin, 35~140Hz). 결과는 캐시. 시각 = 프레임*B_HOP/SR."""
    import librosa
    f = OUT / sid / "bass_f0.npz"
    if f.exists():
        z = np.load(f)
        return z["f0"], z["vp"]
    y = librosa.resample(bass.mean(0), orig_sr=SR, target_sr=B_FS)
    hop = int(round(B_HOP * B_FS / SR))  # 23 샘플 ≈ 11.6ms
    f0, vflag, vp = librosa.pyin(y, fmin=35, fmax=140, sr=B_FS, frame_length=512, hop_length=hop,
                                 center=True)
    f0 = np.nan_to_num(f0)
    f0[~vflag] = 0.0
    np.savez(f, f0=f0, vp=vp)
    return f0, vp


def harm_measure(Z: np.ndarray, freqs: np.ndarray, f: np.ndarray) -> np.ndarray:
    """프레임마다 주파수 f(t) 둘레 ±2빈의 크기 합(제곱합의 제곱근). Z (F, T), f (T,)"""
    df = freqs[1]
    k = np.rint(f / df).astype(int)
    out = np.zeros(len(f))
    T = Z.shape[1]
    for d in range(-2, 3):
        kk = np.clip(k + d, 0, Z.shape[0] - 1)
        out += np.abs(Z[kk, np.arange(T)]) ** 2
    out[f <= 0] = 0
    return np.sqrt(out)


def run_bass(sid: str, t0: float, t1: float, kmax: int = 8, fmax_h: float = 450.0, clean_db: float = -22.0,
             gap_db: float = 3.0, ratio_src: str = "bass") -> dict:
    """남은 기본음(120Hz 아래, 원곡과 거의 같음)의 음높이·세기를 따라가고, 같은 곡 보컬 없는 구간의
    베이스 배음 비율(h_k/h_1)을 배워 깎인 배음(2~8차, 450Hz 아래)을 사인파로 다시 붙인다.
    상한: 원곡 믹스의 같은 배음 크기(원곡보다 크게 만들지 않음 = A1 범위 안)."""
    S = load_song(sid)
    mix, now, voc = S["mix"], S["now"], S["voc"]
    bass = S["mix_demucs"]["bass"]
    n = mix.shape[1]
    f0, vp = bass_f0(sid, bass)
    stf = lambda x: _stft(x.mean(0), fs=SR, nperseg=B_NFFT, noverlap=B_NFFT - B_HOP)  # noqa: E731
    i0, i1 = int(t0 * SR), int(t1 * SR)
    pad = int(1.0 * SR)
    c0, c1 = max(0, i0 - pad), min(n, i1 + pad)
    freqs, _, ZB = stf(bass)
    _, _, ZM = stf(mix)
    T = min(ZB.shape[1], len(f0))
    f0 = f0[:T]
    vr = vocal_ratio_db(voc, mix, hop=B_HOP)
    vr = np.pad(vr, (0, max(0, T - len(vr))), constant_values=vr[-1])[:T]
    voiced = (f0 > 0) & (vp[:T] > 0.5)
    ZR = ZB if ratio_src == "bass" else ZM  # 'mix' = 보컬 없는 구간의 원곡(반주 전체) 배음 비율
    h1B = harm_measure(ZB[:, :T], freqs, f0)
    h1R = harm_measure(ZR[:, :T], freqs, f0)
    loud = h1B > np.percentile(h1B[voiced], 30) if voiced.any() else voiced
    clean = voiced & loud & (vr < clean_db)
    # 배음 비율 학습(보컬 없는 구간, 원곡 베이스 스템). f0 대역 3개로 나눠 중앙값
    fb = [(35, 55), (55, 80), (80, 141)]
    R = np.zeros((len(fb), kmax + 1))
    cnt = []
    for bi, (lo, hi) in enumerate(fb):
        m = clean & (f0 >= lo) & (f0 < hi)
        cnt.append(int(m.sum()))
        if m.sum() < 20:
            m = clean
        for k in range(2, kmax + 1):
            hk = harm_measure(ZR[:, :T], freqs, k * f0)
            R[bi, k] = np.median(hk[m] / (h1R[m] + 1e-9)) if m.any() else 0
    # 대상 구간: 지금 MR의 배음과 목표(h1_MR * R)를 비교
    _, _, ZN = stf(now[:, c0:c1])
    _, _, ZX = stf(mix[:, c0:c1])
    fr0 = c0 // B_HOP
    Tn = ZN.shape[1]
    idx = np.clip(np.arange(Tn) + fr0, 0, T - 1)
    fseg = np.where(voiced[idx], f0[idx], 0.0)
    h1N = harm_measure(ZN, freqs, fseg)
    act = (vr[idx] > clean_db) & (fseg > 0)
    t_samp = np.arange(c1 - c0)
    # 사인파 1개의 측정값(±2빈) 보정 상수
    Zc = stf(np.sin(2 * np.pi * 100.0 * np.arange(SR) / SR)[None, :])[2]
    cal = harm_measure(Zc, freqs, np.full(Zc.shape[1], 100.0))[10:-10].mean()
    # f0 시간축(프레임) -> 샘플, 위상 연속
    tf = np.arange(Tn) * B_HOP
    f_s = np.interp(t_samp, tf, fseg)
    phase = 2 * np.pi * np.cumsum(f_s) / SR
    add = np.zeros(c1 - c0)
    gains = []
    smooth = lambda a: np.convolve(a, np.ones(5) / 5, mode="same")  # noqa: E731
    for k in range(2, kmax + 1):
        hk = harm_measure(ZN, freqs, k * fseg)
        cap = harm_measure(ZX, freqs, k * fseg)
        rk = np.array([R[next((bi for bi, (lo, hi) in enumerate(fb) if lo <= f < hi), 2), k] for f in fseg])
        tgt = np.minimum(h1N * rk, cap)
        need = np.where(act & (k * fseg < fmax_h) & (tgt > hk * 10 ** (gap_db / 20)), tgt - hk, 0.0)
        need = smooth(need)
        amp = np.interp(t_samp, tf, need / cal)
        add += amp * np.sin(k * phase)
        if act.any():
            gains.append(round(float(20 * np.log10((np.mean((hk + need)[act]) + 1e-9) / (np.mean(hk[act]) + 1e-9))), 2))
    # 1차 고역 차단(450Hz) 없이도 배음만 들어가지만, 위상 급변 방지를 위해 f0 끊김 자리에서 짧게 페이드
    addst = np.tile(add, (now.shape[0], 1)).astype(np.float32)
    restored = now.copy()
    restored[:, c0:c1] += addst
    # 이음매: 유성 시작/끝(f0가 0에서 바뀌는 곳)
    on = np.flatnonzero(np.diff((need > 0).astype(int)) != 0) * B_HOP
    info = dict(branch="bass", sid=sid, t0=t0, t1=t1, ratio_db={f"{lo}-{hi}Hz": [round(float(20 * np.log10(R[bi, k] + 1e-9)), 1)
                                                               for k in range(2, kmax + 1)] for bi, (lo, hi) in enumerate(fb)},
                clean_frames_per_f0band=cnt, voiced_frac_seg=round(float(voiced[idx].mean()), 2),
                active_frac_seg=round(float(act.mean()), 2), harm_gain_db_k2_8=gains, _voc=voc[:, c0:c1])
    info["ratio_src"] = ratio_src
    case = OUT / sid / (f"bass_{int(t0)}_{int(t1)}" + ("" if ratio_src == "bass" else f"_{ratio_src}"))
    return save_case(case, mix[:, c0:c1], now[:, c0:c1], restored[:, c0:c1], info, splices=[int(s) for s in on])


# ---------------- 갈래 3: 멜로디 악기 ----------------
def beats_of(sid: str, now: np.ndarray) -> np.ndarray:
    import librosa
    f = OUT / sid / "beats.npy"
    if f.exists():
        return np.load(f)
    _, b = librosa.beat.beat_track(y=now.mean(0), sr=SR, hop_length=512, units="samples")
    b = np.asarray(b, int)
    np.save(f, b)
    return b


def chroma_of(x: np.ndarray) -> np.ndarray:
    import librosa
    c = librosa.feature.chroma_stft(y=x.mean(0), sr=SR, n_fft=8192, hop_length=2048)
    v = c.mean(1)
    return v / (np.linalg.norm(v) + 1e-9)


def run_melody(sid: str, t0: float, t1: float, clean_db: float = -22.0, mix_w: float = 0.6,
               level: float = 1.0, xf_s: float = 0.02) -> dict:
    """박자 단위 모자이크: 보컬 없는 박자의 원곡 'other' 스템(htdemucs, 리드·현악·피아노)을 재료로,
    합창 박자마다 화성(크로마)이 가장 닮은 재료 박자를 골라 깎인 만큼 더한다.
    목표 화성 = 원곡 크로마(합창이 화음을 부르므로 화성의 대리값) x mix_w + 지금 MR 크로마 x (1-mix_w).
    세기: (원곡 other - 지금 MR other) 에너지만큼, 재료 박자 에너지의 중앙값을 넘지 않게."""
    import librosa
    S = load_song(sid)
    mix, now, voc = S["mix"], S["now"], S["voc"]
    oth, othr = S["mix_demucs"]["other"], S["mr_demucs"]["other"]
    n = mix.shape[1]
    b = beats_of(sid, now)
    vr = vocal_ratio_db(voc, mix)
    sos = butter(4, 150, btype="high", fs=SR, output="sos")
    pool, pfeat, pE = [], [], []
    for k in range(len(b) - 1):
        s0, s1 = b[k], b[k + 1]
        if vr[s0 // 1024: s1 // 1024 + 1].max() < clean_db:
            e = float(np.mean(oth[:, s0:s1] ** 2))
            if e > 0:
                pool.append(k)
                pfeat.append(chroma_of(mix[:, s0:s1]))
                pE.append(e)
    pE = np.array(pE)
    loudpool = pE > np.median(pE) * 0.25 if len(pE) else pE
    pool = [p for p, ok in zip(pool, loudpool) if ok]
    pfeat = [f for f, ok in zip(pfeat, loudpool) if ok]
    pE = pE[loudpool] if len(pE) else pE
    i0, i1 = int(t0 * SR), int(t1 * SR)
    tg = [k for k in range(len(b) - 1) if b[k] >= i0 and b[k + 1] <= i1]
    add = np.zeros_like(now)
    rows, splices = [], []
    xf = int(xf_s * SR)
    prev = None
    for k in tg:
        s0, s1 = b[k], b[k + 1]
        L = s1 - s0
        if vr[s0 // 1024: s1 // 1024 + 1].mean() < -10 or not pool:
            continue
        ft = mix_w * chroma_of(mix[:, s0:s1]) + (1 - mix_w) * chroma_of(now[:, s0:s1])
        ft /= np.linalg.norm(ft) + 1e-9
        sim = np.array([float(ft @ f) for f in pfeat])
        # 마디 안 위치(4박 가정)가 같으면 조금 우대, 바로 앞에서 쓴 재료의 다음 박이면 우대(이어짐)
        bonus = np.array([0.03 * ((p - k) % 4 == 0) + 0.05 * (prev is not None and p == prev + 1) for p in pool])
        j = int(np.argmax(sim + bonus))
        p = pool[j]
        prev = p
        src = oth[:, b[p]:b[p + 1] + xf]
        Ls = b[p + 1] - b[p]
        if abs(Ls / L - 1) > 0.02:
            src = np.stack([librosa.effects.time_stretch(c, rate=Ls / L) for c in src])
        seg = np.zeros((now.shape[0], L + xf), np.float32)
        m = min(seg.shape[1], src.shape[1])
        seg[:, :m] = src[:, :m]
        seg = sosfiltfilt(sos, seg, axis=1).astype(np.float32)
        w = np.ones(L + xf)
        w[:xf] = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2
        w[-xf:] = np.cos(np.linspace(0, np.pi / 2, xf)) ** 2
        seg *= w
        e_def = max(0.0, float(np.mean(oth[:, s0:s1] ** 2)) - float(np.mean(othr[:, s0:s1] ** 2)))
        e_def = min(e_def, float(np.median(pE)))
        e_s = float(np.mean(seg[:, xf:L] ** 2)) + 1e-12
        g = level * np.sqrt(e_def / e_s)
        a0 = s0 - xf // 2
        if a0 < 0 or a0 + L + xf > n:
            continue
        add[:, a0:a0 + L + xf] += g * seg
        splices += [a0, a0 + L + xf]
        rows.append(dict(t=round(s0 / SR, 2), src=round(b[p] / SR, 2), sim=round(float(sim[j]), 2),
                         gain_db=round(20 * np.log10(g + 1e-9), 1)))
    pad = int(1.0 * SR)
    c0, c1 = max(0, i0 - pad), min(n, i1 + pad)
    restored = now + add
    # 화성 일치: 원곡 크로마와 닮음(구간 전체, 박자별 평균)
    def chroma_fit(x):
        return round(float(np.mean([chroma_of(x[:, b[k]:b[k + 1]]) @ chroma_of(mix[:, b[k]:b[k + 1]]) for k in tg])), 3)
    info = dict(branch="melody", sid=sid, t0=t0, t1=t1, pool_beats=len(pool), target_beats=len(tg),
                filled_beats=len(rows), chroma_fit_now=chroma_fit(now) if tg else None,
                chroma_fit_restored=chroma_fit(restored) if tg else None, beats=rows, _voc=voc[:, c0:c1])
    info["xf_s"] = xf_s
    case = OUT / sid / (f"melody_{int(t0)}_{int(t1)}" + ("" if xf_s == 0.02 else f"_xf{int(xf_s * 1000)}"))
    return save_case(case, mix[:, c0:c1], now[:, c0:c1], restored[:, c0:c1], info,
                     splices=[s - c0 for s in splices if c0 <= s < c1])


def main():
    cmd, sid, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    fn = {"drums": run_drums}.get(cmd) or globals().get(f"run_{cmd}")
    kw = dict(a.split("=", 1) for a in sys.argv[5:])
    kw = {k: (v if not v.replace(".", "").replace("-", "").isdigit() else float(v)) for k, v in kw.items()}
    fn(sid, t0, t1, **kw)


if __name__ == "__main__":
    main()

"""현악 분리 평가 (연구소 2026-12-08). 숫자는 참고, 최종은 대표 청취.

    cd engine && .venv/Scripts/python scripts/strings/eval_strings.py str1 gilliaan mega53 ckpt:models/research_ft/str2/step_XXXXX.pt

평가 묶음(모두 10초 조각, 시드 고정)
- pd    : Musopen 검증곡(현악 4중주 Mozart K421 + 피아노 D.958, 학습에 안 씀) + Slakh 검증곡 나머지. 실연 현악. 현악 SDR.
- phx   : PHENICX-Anechoic(무향실 오케스트라 실연, 같은 곡의 현악 vs 관악). **비상업 라이선스 → 평가에만 씀.** 현악 SDR.
- slakh : 어젯밤 지표 그대로(Slakh 검증곡, 'Strings (continued)' 전체 = 현악 → 합창 음색 포함, 참고용).
- fp    : 현악 없는 입력(실연 피아노 / Slakh 나머지)에서 현악 트랙으로 새는 양(dB, 낮을수록 좋음).
- voice : 현악 없는 반주 + 합창(VocalSet)에서 현악 트랙으로 새는 양(dB, 낮을수록 좋음). 반목표 A2 확인용.
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np
import torch

import sc
import sdata as D
import ft_common as F

N = 10 * sc.SR


def sdr(ref, est):
    return float(10 * np.log10(np.sum(ref ** 2) / max(np.sum((est - ref) ** 2), 1e-12)))


def leak(mix, est):
    return float(10 * np.log10((np.mean(est ** 2) + 1e-12) / (np.mean(mix ** 2) + 1e-12)))


def build_sets():
    rng = np.random.default_rng(2026)
    sets = {}
    # pd: 실연 현악(검증곡) + 실연 피아노(검증곡) 또는 Slakh 나머지
    P = D.Pools("val")
    q = [D._ld(p) for p in P.quartet]
    pn = [D._ld(p) for p in P.piano]
    pd = []
    for i in range(24):
        S = D.seg(q[i % len(q)], N, rng)
        if i % 2 == 0:
            O = D.seg(pn[i % len(pn)], N, rng)
        else:
            O = D._fit(sum(F.pan(np.asarray(F.Pool._ld("slakh", f)[:N], np.float32) / 32767, rng) for f in P.sl_oth[i % len(P.sl_oth)]), N)
        S, O = S / D.rms(S), O / D.rms(O) * np.float32(10 ** (rng.uniform(-6, 6) / 20))
        M = S + O
        g = 0.8 / np.abs(M).max()
        pd.append((M * g, S * g))
    sets["pd"] = pd
    # phx: PHENICX 같은 곡 현악 vs 관악, 같은 잔향
    import json as _j
    names = _j.loads((D.SN / "phenicx" / "index.json").read_text())
    phx = []
    for i in range(24):
        nm = names[i % len(names)]
        S0, O0 = D._ld(D.SN / "phenicx" / f"{nm}_strings.npy"), D._ld(D.SN / "phenicx" / f"{nm}_other.npy")
        L = min(S0.shape[1], O0.shape[1])
        for _ in range(20):
            st = int(rng.integers(0, L - N))
            S, O = D.seg(S0, N, rng, st), D.seg(O0, N, rng, st)
            if D.rms(S) > 1e-3 and D.rms(O) > 1e-3:
                break
        sd = int(rng.integers(1 << 30))
        S, O = D.reverb(S, np.random.default_rng(sd), 1.6), D.reverb(O, np.random.default_rng(sd), 1.6)
        M = S + O
        g = 0.8 / np.abs(M).max()
        phx.append((M * g, S * g))
    sets["phx"] = phx
    # slakh: 어젯밤 지표
    tr = F.strings_tracks("val")
    sl = []
    r2 = np.random.default_rng(99)
    while len(sl) < 24:
        M, S = F.make_strings_example(tr, N, r2)
        if F.rms(S) < 1e-3 or F.rms(M - S) < 1e-3:
            continue
        sl.append((M, S))
    sets["slakh"] = sl
    # fp: 현악 없음
    fp = []
    for i in range(12):
        O = D.seg(pn[i % len(pn)], N, rng) if i % 2 == 0 else D._fit(sum(F.pan(np.asarray(F.Pool._ld("slakh", f)[:N], np.float32) / 32767, rng) for f in P.sl_oth[(i * 3) % len(P.sl_oth)]), N)
        fp.append((O * 0.8 / max(np.abs(O).max(), 1e-6), None))
    sets["fp"] = fp
    # fpr: 잔향 긴 피아노(실연·Slakh), 현악 없음 (12-08 str2가 실제 곡 피아노를 현악으로 뽑는 문제를 보고 추가)
    fpr = []
    sli = _j.loads((F.DATA / "slakh" / "index.json").read_text(encoding="utf-8"))
    slp = [st["file"] for t in sorted(sli)[-15:] for st in sli[t]["stems"] if "Piano" in st["program"]]
    for i in range(12):
        if i % 2 == 0:
            O = D.seg(pn[i % len(pn)], N, rng)
        else:
            pf = slp[i % len(slp)]
            for _ in range(10):
                O = D.seg(F.Pool._ld("slakh", pf), N, rng)
                if D.rms(O) > 1e-3:
                    break
        O = D.reverb(O, np.random.default_rng(i), 2.5)
        fpr.append((O * 0.8 / max(np.abs(O).max(), 1e-6), None))
    sets["fpr"] = fpr
    # pdom: 피아노(검증곡 D.958, 잔향) 위에 작은 현악(K421, -18~-6dB). 실제 발라드·뮤지컬 곡 모양
    pdom = []
    r3 = np.random.default_rng(777)  # 다른 묶음의 난수 순서를 바꾸지 않게 따로
    for i in range(16):
        Pn = D.reverb(D.seg(pn[i % len(pn)], N, r3), np.random.default_rng(100 + i), 1.8)
        S = D.seg(q[i % len(q)], N, r3)
        S = S / D.rms(S) * np.float32(10 ** (r3.uniform(-18, -6) / 20))
        M = Pn / D.rms(Pn) + S
        g = 0.8 / np.abs(M).max()
        pdom.append((M * g, S * g))
    sets["pdom"] = pdom
    # voice: 현악 없는 반주 + 합창(합창이 반주보다 0~+12dB)
    vo = []
    for i in range(12):
        O = D._fit(sum(F.pan(np.asarray(F.Pool._ld("slakh", f)[:N], np.float32) / 32767, rng) for f in P.sl_oth[(i * 5) % len(P.sl_oth)]), N)
        V = F.make_choir(P.voc, N, int(rng.integers(4, 12)), rng)
        M = O / D.rms(O) + V / D.rms(V) * np.float32(10 ** (rng.uniform(0, 12) / 20))
        vo.append((M * 0.8 / np.abs(M).max(), None))
    sets["voice"] = vo
    return sets


def runner(name):
    if name in ("gilliaan", "mega53"):
        from ext_models import MODELS
        cfg, ck, _ = MODELS[name]
        m, inst, chunk = sc.load_bsr(cfg, ck)
        m = m.cuda()
        i = inst.index("strings")
        chunk = 220160 if name == "mega53" else chunk
        return lambda x: sc.sep_chunked(m, x, chunk, len(inst))[i], m
    p = sc.ENGINE / "models" / "research_ft" / "str1" / "step_03000.pt" if name == "str1" else sc.ENGINE / name.split(":", 1)[1]
    m = F.build_model()
    m.load_state_dict(torch.load(p, map_location="cpu", weights_only=False)["model"])
    m = m.cuda().eval()
    return lambda x: F.separate_vocals(m, x), m


def main():
    sc.cap_gpu(0.5)
    names = sys.argv[1:]
    sets = build_sets()
    res = {}
    for nm in ["baseline"] + names:
        r = {}
        if nm == "baseline":
            for k in ("pd", "phx", "slakh", "pdom"):
                v = []
                for M, S in sets[k]:
                    a = float(np.sum(M * S) / np.sum(M * M))
                    v.append(sdr(S, a * M))
                r[k] = round(float(np.mean(v)), 2)
            res[nm] = r
            print(nm, r, flush=True)
            continue
        f, m = runner(nm)
        t = time.time()
        for k in ("pd", "phx", "slakh", "pdom"):
            v = [sdr(S, f(M)) for M, S in sets[k]]
            r[k] = round(float(np.mean(v)), 2)
            r[k + "_med"] = round(float(np.median(v)), 2)
        for k in ("fp", "fpr", "voice"):
            r[k] = round(float(np.mean([leak(M, f(M)) for M, _ in sets[k]])), 1)
        r["sec"] = round(time.time() - t, 1)
        res[nm] = r
        print(nm, r, flush=True)
        del m, f
        torch.cuda.empty_cache()
    out = sc.OUT / "eval"
    out.mkdir(parents=True, exist_ok=True)
    tag = time.strftime("%H%M")
    (out / f"eval_{tag}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

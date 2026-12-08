"""악기 하나 분리 평가 (연구소 2026-12-09). 숫자는 참고, 최종은 대표 청취.

    cd engine && .venv/Scripts/python scripts/inst/eval_inst.py piano 6s ckpt:models/research_ft/pno1/keep_08000.pt [--cpu]

모델: 6s(htdemucs_6s, 상업 불가 → 비교 기준만) | ckpt:<경로>(우리 모델) | str5
평가 묶음(10초 조각, 시드 고정, 검증 데이터만 = 학습에 안 쓴 곡)
- real  : 실연 목표(피아노 = Musopen D.958, 기타 = 검증 기타) + 혼동 상대(4중주 K421 / Slakh 반주 / 기타 또는 피아노). 목표 SDR(dB, 클수록 좋음)
- slakh : Slakh 검증곡, 같은 곡의 목표 vs 나머지. 목표 SDR
- fp    : 목표 없는 반주에서 목표 트랙으로 새는 양(dB, 입력 대비, 작을수록 좋음) = '피아노 없는 곳 오검출'
- conf  : 제일 헷갈리는 악기 하나만(피아노 → 기타, 기타 → 현악 4중주·트레몰로)에서 새는 양
- voice : 목표 없는 반주 + 합창(합창이 0~+12dB 큼)에서 새는 양(반목표 A2)
- lead  : 목표 없는 반주 + 리드 보컬 한 명(0~+9dB)에서 새는 양(A2)
- leadi : 리드 악기(신스 리드·금관·목관·오르간)만에서 새는 양(Raise you up 2:04 str5 약점)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

if "--cpu" in sys.argv:
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    sys.argv.remove("--cpu")

import numpy as np  # noqa: E402
import torch  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import idata as D  # noqa: E402
import ft_common as F  # noqa: E402

N = 10 * D.SR
OUT = F.ENGINE / "out" / "research" / "inst_eval"


def sdr(ref, est):
    return float(10 * np.log10(np.sum(ref ** 2) / max(np.sum((est - ref) ** 2), 1e-12)))


def leak(mix, est):
    return float(10 * np.log10((np.mean(est ** 2) + 1e-12) / (np.mean(mix ** 2) + 1e-12)))


def norm(x):
    return x / D.rms(x)


def _nz(fn, tries=10):
    for _ in range(tries):
        x = fn()
        if x is not None and D.rms(x) > 2e-3:
            return x
    return x


def build_sets(task):
    rng = np.random.default_rng(2026)
    P = D.pools("val", task)
    if task == "piano":
        P.guitar = {}  # 피아노 평가 묶음 v1은 실연 기타 없이 고정(6s 결과 캐시와 맞춤)
    quart = [D._ld(p) for p in P.quartet]
    pian = [D._ld(p) for p in P.piano]
    sl_nt = [o for (_, o, _) in P.sl if o]  # 목표 없는 Slakh 반주

    def acc_nt(i):
        O = sl_nt[i % len(sl_nt)]

        def g():
            st = int(rng.integers(0, 20 * D.SR))
            return D._fit(sum(D._slakh(f, N, rng, st) for f in O), N)
        return _nz(g)

    if task == "piano":
        tgt_real = lambda i: _nz(lambda: D.seg(pian[i % len(pian)], N, rng))
        conf1 = lambda i: _nz(lambda: P.slakh_one(P.sl_guitar, N, rng)) if (i % 2 or not P.guitar) else _nz(lambda: P.real_guitar(N, rng))
    elif task == "guitar":
        tgt_real = lambda i: _nz(lambda: P.real_guitar(N, rng))
        conf1 = lambda i: _nz(lambda: D.seg(quart[i % len(quart)], N, rng)) if i % 2 == 0 else _nz(lambda: P.slakh_one(P.sl_tremolo, N, rng))
    else:
        tgt_real = lambda i: _nz(lambda: D.seg(quart[i % len(quart)], N, rng))
        conf1 = lambda i: _nz(lambda: D.seg(pian[i % len(pian)], N, rng))
    other_real = [lambda i: _nz(lambda: D.seg(quart[i % len(quart)], N, rng)) if task != "strings" else _nz(lambda: D.seg(pian[i % len(pian)], N, rng)),
                  acc_nt, conf1]
    sets = {}
    real = []
    for i in range(24):
        S = tgt_real(i)
        O = other_real[i % 3](i)
        S, O = norm(S), norm(O) * np.float32(10 ** (rng.uniform(-6, 6) / 20))
        M = S + O
        g = 0.8 / np.abs(M).max()
        real.append((M * g, S * g))
    sets["real"] = real
    sl = []
    k = 0
    while len(sl) < 16 and k < 200:
        T, O, _ = P.sl_t[k % len(P.sl_t)]
        k += 1
        if not O:
            continue
        st = int(rng.integers(0, 20 * D.SR))
        S = D._fit(sum(D._slakh(f, N, rng, st) for f in T), N)
        Oo = D._fit(sum(D._slakh(f, N, rng, st) for f in O), N)
        if D.rms(S) < 2e-3 or D.rms(Oo) < 2e-3:
            continue
        M = S + Oo
        g = 0.8 / np.abs(M).max()
        sl.append((M * g, S * g))
    sets["slakh"] = sl
    fp = []
    for i in range(12):
        O = acc_nt(i) if i % 3 else other_real[0](i)
        O = O + (norm(_nz(lambda: P.real_guitar(N, rng))) * D.rms(O) if (task == "piano" and P.guitar and i % 4 == 1) else 0)
        fp.append((O * 0.8 / np.abs(O).max(), None))
    sets["fp"] = fp
    conf = []
    for i in range(12):
        O = D.reverb(conf1(i), np.random.default_rng(i), 1.5) if i % 2 else conf1(i)
        conf.append((O * 0.8 / np.abs(O).max(), None))
    sets["conf"] = conf
    vo, le = [], []
    for i in range(12):
        O = acc_nt(i + 5)
        V = F.make_choir(P.voc, N, int(rng.integers(4, 12)), rng)
        M = norm(O) + norm(V) * np.float32(10 ** (rng.uniform(0, 12) / 20))
        vo.append((M * 0.8 / np.abs(M).max(), None))
        O = acc_nt(i + 9)
        V = P.lead(N, rng)
        M = norm(O) + norm(V) * np.float32(10 ** (rng.uniform(0, 9) / 20))
        le.append((M * 0.8 / np.abs(M).max(), None))
    sets["voice"], sets["lead"] = vo, le
    # leadi: 리드 악기(신스 리드·금관·목관·오르간)만. 다른 묶음 난수 순서를 안 바꾸게 따로(12-09 추가)
    r4 = np.random.default_rng(4242)
    li = []
    for i in range(12):
        x = None
        for _ in range(10):
            f = P.sl_lead[int(r4.integers(len(P.sl_lead)))]
            x = D._slakh(f, N, r4, int(r4.integers(0, 20 * D.SR)))
            if D.rms(x) > 2e-3:
                break
        if i % 2:
            x = D.reverb(x, np.random.default_rng(i), 1.2)
        li.append((x * 0.8 / np.abs(x).max(), None))
    sets["leadi"] = li
    return sets


def runner(name, task, sets_key):
    if name == "6s":
        return sixs_runner(task, sets_key)
    p = F.ENGINE / "models" / "research_ft" / "str5" / "keep_14000.pt" if name == "str5" else F.ENGINE / name.split(":", 1)[1]
    m = F.build_model()
    m.load_state_dict(torch.load(p, map_location="cpu", weights_only=False)["model"])
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    m = m.to(dev).eval()
    return lambda x, key=None: F.separate_vocals(m, x, device=dev)


def sixs_runner(task, sets_key):
    """htdemucs_6s의 piano/guitar(현악은 없음). 결과는 캐시(같은 묶음이면 다시 안 돌림)."""
    stem = {"piano": "piano", "guitar": "guitar"}[task]
    cache = OUT / f"6s_{task}_{sets_key}.npz"
    store = dict(np.load(cache)) if cache.exists() else {}
    state = {"raw": None}

    def f(x, key):
        if key in store:
            return store[key]
        if state["raw"] is None:
            sys.path.insert(0, str(F.ENGINE / "scripts"))
            from round2_build import no_checksum_sep
            state["raw"] = no_checksum_sep("htdemucs_6s.yaml", OUT / "_work")
        from round2_build import sep_all_stems
        y = sep_all_stems(state["raw"], x, OUT / "_work")[stem]
        store[key] = y.astype(np.float32)
        np.savez(cache, **store)
        return y
    return f


def main():
    task = sys.argv[1]
    names = sys.argv[2:]
    if torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(0.2, 0)
    OUT.mkdir(parents=True, exist_ok=True)
    sets = build_sets(task)
    key = "v1"
    res = {}
    r = {}
    for k in ("real", "slakh"):
        v = []
        for M, S in sets[k]:
            a = float(np.sum(M * S) / np.sum(M * M))
            v.append(sdr(S, a * M))
        r[k] = round(float(np.mean(v)), 2)
    res["baseline"] = r
    print("baseline", r, flush=True)
    for nm in names:
        f = runner(nm, task, key)
        t = time.time()
        r = {}
        for k in ("real", "slakh"):
            v = [sdr(S, f(M, f"{k}{i}")) for i, (M, S) in enumerate(sets[k])]
            r[k] = round(float(np.mean(v)), 2)
            r[k + "_med"] = round(float(np.median(v)), 2)
        for k in ("fp", "conf", "voice", "lead", "leadi"):
            r[k] = round(float(np.mean([leak(M, f(M, f"{k}{i}")) for i, (M, _) in enumerate(sets[k])])), 1)
        r["sec"] = round(time.time() - t, 1)
        res[nm] = r
        print(nm, r, flush=True)
        del f
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    (OUT / f"eval_{task}_{time.strftime('%m%d_%H%M')}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

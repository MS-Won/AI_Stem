"""MR fullness(mr1) 실제 곡 평가 (연구소 2026-12-09). 숫자는 참고, 최종은 대표 청취.

    cd engine && .venv/Scripts/python scripts/inst/mr_eval.py [--cpu] ckpt:models/research_ft/mr1/keep_XXXXX.pt [...]

곡·구간 = 12-07 청취 라운드 separation-r2와 같은 6곳(대표 판정: 01·02에서 fullness v3 승).
비교(모두 '분리 단계'만, A1 투영: 칸마다 |MR| <= |원곡|):
- KIM  : 운영 Kim(audio-separator, 곡 전체 캐시 out/listening/<sid>/stems_cache)
- NOW  : 지금 운영 분리 = avg(Kim, HQ4)
- FULL : Gabox fullness v3(비교용만, 라이선스 계약 요구로 쓰지 않음. 캐시 sepbench2/full)
- KIM0 : Kim 원본을 우리 추론 함수(8초 조각)로 → 미세조정본과 같은 조건의 출발점
- 후보 : 미세조정 체크포인트(같은 추론 함수)
지표(구간 안, 보컬 있는 프레임): 남은 양 ret_<대역>(MR/원곡, dB, 0에 가까울수록 반주를 덜 깎음),
누출 leak = MR을 Kim으로 다시 분리한 보컬 / 원곡(dB, 작을수록 좋음 = A2), 그리고 1초 단위 중역(250~2000Hz) 남은 양.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

if "--cpu" in sys.argv:
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    sys.argv.remove("--cpu")

import numpy as np  # noqa: E402
import torch  # noqa: E402

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1]
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / "overnight")); sys.path.insert(0, str(ENGINE / "src"))
import ft_common as F  # noqa: E402
from mrengine.audio_io import SR, load_audio  # noqa: E402
from mrengine.spectral import istft, stft  # noqa: E402
from separation_bench import clamp_mix  # noqa: E402
from separation_cut import BANDS, band_power, db, windowed  # noqa: E402

LISTEN = ENGINE / "out" / "listening"
FULLDIR = ENGINE / "out" / "research" / "sepbench2" / "full"
OUT = ENGINE / "out" / "research" / "mr1"
KIM, HQ4 = "vocals_mel_band_roformer.ckpt", "UVR-MDX-NET-Inst_HQ_4.onnx"
FULLM = "mel_band_roformer_instrumental_fullness_v3_gabox.ckpt"
PAD = 4.0
SONGS = [("01", "s02", 38.0, 54.0), ("02", "s01", 140.0, 155.0), ("03", "s16", 84.0, 99.0),
         ("04", "s15", 69.5, 84.5), ("05", "s19", 54.0, 69.0), ("06", "s20", 157.5, 172.5)]


def a1(x, mix):
    return np.stack([istft(clamp_mix(stft(x[c:c + 1]), stft(mix[c:c + 1])), mix.shape[1])[0] for c in range(mix.shape[0])])


def mix_of(sid):
    idx = json.loads((LISTEN / "index.json").read_text(encoding="utf-8"))
    return load_audio(ENGINE.parent / idx[sid])


_kim = {}


def kim_model(dev):
    if "m" not in _kim:
        _kim["m"] = F.build_model().to(dev).eval()
    return _kim["m"]


def score(MR, M, vocE, dev):
    SM, SR_ = stft(M), stft(MR)
    Wm = {b: windowed(v) for b, v in band_power(SM).items()}
    Wr = {b: windowed(v) for b, v in band_power(SR_).items()}
    Wv = {b: windowed(v) for b, v in band_power(stft(vocE)).items()}
    am = sum(Wm.values())
    has_v = (db(sum(Wv.values()), am) > -10) & (db(am, am.max()) > -45)
    rv = F.separate_vocals(kim_model(dev), MR, device=dev)
    Wrv = sum(windowed(v) for v in band_power(stft(rv)).values())
    out = {"leak": float(db(Wrv[has_v].sum(), am[has_v].sum()))}
    for b in ("bass", "mid", "up"):
        out[f"ret_{b}"] = float(db(Wr[b][has_v].sum(), Wm[b][has_v].sum()))
    t = np.arange(len(am)) * 0.1 + 0.2
    out["mid_1s"] = [round(float(db(Wr["mid"][(t >= s) & (t < s + 1)].sum(), Wm["mid"][(t >= s) & (t < s + 1)].sum())), 1)
                     for s in range(int(t[-1]))]
    return out


def main():
    names = sys.argv[1:]
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if dev == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.25, 0)
    OUT.mkdir(parents=True, exist_ok=True)
    cache = OUT / "real_cache"
    cache.mkdir(exist_ok=True)
    res = {}
    models = {}
    for no, sid, t0, t1 in SONGS:
        mix = mix_of(sid)
        a, b = int(t0 * SR), int(t1 * SR)
        pa, pb = max(0, a - int(PAD * SR)), min(mix.shape[1], b + int(PAD * SR))
        M = mix[:, a:b]
        vocE = np.load(LISTEN / sid / "vocals.npy")[:, a:b] if (LISTEN / sid / "vocals.npy").exists() else \
            np.load(LISTEN / sid / "stems_cache" / KIM / "vocals.npy")[:, a:b]
        cands = {}
        ki = np.load(LISTEN / sid / "stems_cache" / KIM / "instrumental.npy")[:, a:b]
        hi = np.load(LISTEN / sid / "stems_cache" / HQ4 / "instrumental.npy")[:, a:b]
        cands["KIM"] = ki
        cands["NOW"] = (ki + hi) / 2
        fd = FULLDIR / sid / FULLM
        if (fd / "instrumental.npy").exists():
            cands["FULL"] = np.load(fd / "instrumental.npy")[:, a:b]
        for nm in ["KIM0"] + names:
            cf = cache / f"{nm.replace(':', '_').replace('/', '_')}_{sid}.npy"
            if cf.exists() and nm == "KIM0":
                v = np.load(cf)
            else:
                if nm not in models:
                    m = F.build_model()
                    if nm != "KIM0":
                        m.load_state_dict(torch.load(ENGINE / nm.split(":", 1)[1], map_location="cpu", weights_only=False)["model"])
                    models = {nm: m.to(dev).eval()}
                v = F.separate_vocals(models[nm], mix[:, pa:pb], device=dev)[:, a - pa:a - pa + (b - a)]
                np.save(cf, v)
            cands[nm] = M - v
        r = {}
        for k, x in cands.items():
            MR = a1(x, M)
            r[k] = score(MR, M, vocE, dev)
            np.save(cache / f"MR_{k.replace(':', '_').replace('/', '_')}_{sid}.npy", MR)
        res[no] = r
        print(no, sid, {k: (round(v["ret_mid"], 1), round(v["ret_up"], 1), round(v["leak"], 1)) for k, v in r.items()}, flush=True)
    tag = "_".join(Path(n.split(":", 1)[-1]).parent.name + Path(n).stem.replace("keep_", "") for n in names) or "base"
    (OUT / f"real_{tag}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

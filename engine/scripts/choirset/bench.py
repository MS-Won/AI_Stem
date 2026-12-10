"""동호회 합창 시험지(12-10): 정답 MR이 있는 실제 합창 곡에서 엔진 MR이 얼마나 맞나.

    cd engine && .venv/Scripts/python scripts/choirset/bench.py build        # 시험지 만들기(정렬한 mr·voice를 더해 정확한 mix)
    cd engine && .venv/Scripts/python scripts/choirset/bench.py run NOW      # 운영 엔진(CLI 기본값) 돌리기
    cd engine && .venv/Scripts/python scripts/choirset/bench.py score NOW    # 점수

시험지 곡 = MR·육성 둘 다 깨끗한 5곡(Raise you up 파일 오류, 로렐라이 MR에 목소리 섞임 → 제외).
mix = g_mr·shift(mr) + g_v·voice (원래 합친 버전에 최소제곱으로 맞춘 이득), 정답 MR = g_mr·shift(mr).
지표(곡별, 1초 프레임):
- sdr_all   : MR SDR 전체(dB, 클수록 좋음)
- sdr_choir : 합창이 부르는 프레임(voice가 mix 대비 -20dB 이상)만의 MR SDR
- keep      : 합창 프레임에서 엔진 MR 크기 / 정답 MR 크기(dB, 0이면 반주를 안 깎음, 음수면 텅 빔)
- leak      : 합창 프레임에서 (엔진 MR - 정답 MR) 중 voice와 같은 방향 몫(dB, mix 대비, 작을수록 좋음 = 합창이 덜 남음)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from align import lag_of, shift  # noqa: E402
from check import db, load_audio, songs  # noqa: E402

ENGINE = HERE.parents[1]
sys.path.insert(0, str(ENGINE / "src"))
from mrengine.audio_io import write_wav  # noqa: E402

OUT = ENGINE / "out" / "research" / "choirset"
TEST = OUT / "test"
EXCLUDE = ("Raise you up", "로렐라이 언덕의 여인들")
SR = 44100


def build():
    meta = {}
    for i, (name, fs) in enumerate(songs()):
        if name in EXCLUDE:
            continue
        x = {k: load_audio(str(p)) for k, p in fs.items()}
        n = x["mix"].shape[1]
        r = (x["mix"] - shift(x["voice"], 0, n)).mean(0)
        L, cc = lag_of(r, x["mr"].mean(0), 10 * SR)
        mr, v = shift(x["mr"], L, n), shift(x["voice"], 0, n)
        g, *_ = np.linalg.lstsq(np.stack([mr.ravel(), v.ravel()], 1), x["mix"].ravel(), rcond=None)
        mr, v = (g[0] * mr).astype(np.float32), (g[1] * v).astype(np.float32)
        mix = mr + v
        pk = float(np.abs(mix).max())
        if pk > 0.98:
            mix, mr, v = mix * 0.98 / pk, mr * 0.98 / pk, v * 0.98 / pk
        sid = f"c{i:02d}"
        d = TEST / sid
        d.mkdir(parents=True, exist_ok=True)
        for k, a in (("mix", mix), ("mr_true", mr), ("voice", v)):
            write_wav(d / f"{k}.wav", a)
        meta[sid] = {"name": name, "lag": L, "corr": round(cc, 3), "g_mr": float(g[0]), "g_v": float(g[1]), "sec": round(n / SR, 1)}
        print(sid, name, meta[sid])
    (TEST / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


def run(tag, extra):
    for d in sorted(p for p in TEST.iterdir() if p.is_dir()):
        out = OUT / "runs" / tag / d.name
        if (out / "mr_restored.wav").exists():
            continue
        cmd = [sys.executable, "-m", "mrengine.cli", str(d / "mix.wav"), "--out", str(out), *extra]
        print(" ".join(cmd[-3:]), flush=True)
        subprocess.run(cmd, cwd=ENGINE, check=True)


def frames(x, f=SR):
    n = x.shape[-1] // f
    return x[..., : n * f].reshape(x.shape[0], n, f)


def score(tag, which="mr_restored.wav"):
    meta = json.loads((TEST / "meta.json").read_text(encoding="utf-8"))
    rows = {}
    for sid, m in meta.items():
        d = TEST / sid
        mix, mt, v = (load_audio(str(d / f"{k}.wav")) for k in ("mix", "mr_true", "voice"))
        me = load_audio(str(OUT / "runs" / tag / sid / which))
        n = min(mix.shape[1], me.shape[1])
        mix, mt, v, me = mix[:, :n], mt[:, :n], v[:, :n], me[:, :n]
        F = {k: frames(a) for k, a in (("mix", mix), ("mt", mt), ("v", v), ("me", me))}
        e = lambda a: np.sum(a ** 2, axis=(0, 2))  # noqa: E731
        choir = 10 * np.log10(e(F["v"]) / (e(F["mix"]) + 1e-12) + 1e-12) > -20
        err = F["me"] - F["mt"]
        sdr = lambda sel: float(10 * np.log10(e(F["mt"])[sel].sum() / (e(err)[sel].sum() + 1e-12)))  # noqa: E731
        keep = float(10 * np.log10(e(F["me"])[choir].sum() / (e(F["mt"])[choir].sum() + 1e-12)))
        # 오차 중 voice 방향 몫(프레임별 투영)
        vv = F["v"]
        proj = np.sum(err * vv, axis=(0, 2)) / (e(vv) + 1e-12)
        leak_e = (np.clip(proj, 0, None) ** 2 * e(vv))[choir].sum()
        leak = float(10 * np.log10(leak_e / (e(F["mix"])[choir].sum() + 1e-12) + 1e-12))
        rows[sid] = {"name": m["name"], "sdr_all": round(sdr(np.ones_like(choir)), 2), "sdr_choir": round(sdr(choir), 2),
                     "sdr_inst": round(sdr(~choir), 2) if (~choir).any() else None, "keep": round(keep, 2), "leak": round(leak, 1),
                     "choir_frac": round(float(choir.mean()), 2)}
        print(sid, rows[sid])
    avg = {k: round(float(np.mean([r[k] for r in rows.values() if r[k] is not None])), 2) for k in ("sdr_all", "sdr_choir", "keep", "leak")}
    print(tag, "평균", avg)
    (OUT / f"score_{tag}.json").write_text(json.dumps({"rows": rows, "avg": avg}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "build":
        build()
    elif cmd == "run":
        run(sys.argv[2], sys.argv[3:])
    elif cmd == "score":
        score(sys.argv[2], *(sys.argv[3:4]))

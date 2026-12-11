"""청음 라운드 kimonly-r1(12-11): 분리 단계를 Kim 단독으로 바꾼 완성 MR vs 지금 운영(Kim+HQ4 평균).

    cd engine && .venv/Scripts/python scripts/kimonly_round.py run     # 곡 전체를 엔진 CLI로 두 번(GPU)
    cd engine && .venv/Scripts/python scripts/kimonly_round.py clips   # 블라인드 X/Y 클립 + 정답표(engine/out에만)

근거: 합창 시험지(동호회 녹음)에서 Kim 단독 분리가 +0.6~0.9dB, 누출 -2~3dB (docs/company/research/2026-12-11-mr2-choir.md).
뒷단(복구·음량 맞춤 상한 1.5dB·잔여 감쇄)은 둘 다 운영과 같은 CLI 기본값.
"""
from __future__ import annotations

import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))
from mrengine.audio_io import SR, load_audio, write_wav  # noqa: E402

ROUND = "2026-12-11-kimonly-r1"
OUT = ENGINE / "out" / "research" / "kimonly"
CHOIR = ENGINE / "out" / "research" / "choirset"
CLIPDIR = ROOT / "listening" / "rounds" / ROUND / "clips"
KIM = "vocals_mel_band_roformer.ckpt"
SEC = 15.0
# (번호, 이름, 원곡 경로 또는 시험지 sid, 시작 초 또는 None=자동)
SONGS = [
    ("01", "You'll be found (동호회, 시험곡)", "c03", None),
    ("02", "해바라기 (동호회, 시험곡)", "c06", None),
    ("03", "Bohemian Rhapsody", "s01", 140.0),
    ("04", "The Circle of Life", "s02", 38.0),
    ("05", "Do You Hear the People Sing", "s15", 69.5),
    ("06", "주기도문", "s19", 54.0),
    ("07", "히브리 노예들의 합창", "s20", 157.5),
    ("08", "낡은 침대를 타고 (일반 가요)", "s00", None),
    ("09", "Seasons of Love (뮤지컬)", "s08", None),
]


def src_of(sid):
    if sid.startswith("c"):
        return CHOIR / "test" / sid / "mix.wav"
    idx = json.loads((ENGINE / "out" / "listening" / "index.json").read_text(encoding="utf-8"))
    return ROOT / idx[sid]


def out_of(sid, cand):
    if sid.startswith("c"):  # 합창 시험지 bench 결과 재사용(NEW = 운영, KIMONLY = Kim 단독)
        return CHOIR / "runs" / ("NEW" if cand == "NOW" else "KIMONLY") / sid
    return OUT / sid / cand


def run():
    (OUT / "in").mkdir(parents=True, exist_ok=True)
    for _, _, sid, _ in SONGS:
        if sid.startswith("c"):
            continue
        src = OUT / "in" / f"{sid}{src_of(sid).suffix}"  # 외부 도구에는 ASCII 이름
        if not src.exists():
            shutil.copy(src_of(sid), src)
        for cand, extra in (("NOW", []), ("KIM", ["--models", KIM])):
            o = out_of(sid, cand)
            if (o / "mr_restored.wav").exists():
                continue
            print(sid, cand, flush=True)
            subprocess.run([sys.executable, "-m", "mrengine.cli", str(src), "--out", str(o), *extra], cwd=ENGINE, check=True)


def auto_start(sid):
    """합창 시험곡: voice가 가장 큰 15초. 그 밖: 보컬 추정이 가장 큰 15초."""
    v = load_audio(str(CHOIR / "test" / sid / "voice.wav")) if sid.startswith("c") else load_audio(str(out_of(sid, "NOW") / "vocals.wav"))
    e = np.convolve(np.mean(v ** 2, 0)[:: SR // 10], np.ones(int(SEC * 10)), "valid")
    return float(np.argmax(e)) / 10


def fade(x, ms=20):
    k = int(SR * ms / 1000)
    w = np.linspace(0, 1, k, dtype=np.float32)
    x = x.copy()
    x[:, :k] *= w
    x[:, -k:] *= w[::-1]
    return x


def clips():
    CLIPDIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(1211)
    key = {}
    for no, name, sid, t0 in SONGS:
        t0 = auto_start(sid) if t0 is None else t0
        a, b = int(t0 * SR), int((t0 + SEC) * SR)
        order = ["NOW", "KIM"]
        rng.shuffle(order)
        for lab, cand in zip("XY", order):
            x = load_audio(str(out_of(sid, cand) / "mr_restored.wav"))[:, a:b]
            write_wav(CLIPDIR / f"{no}_{lab}.wav", fade(x))
        key[no] = {"name": name, "sid": sid, "start": round(t0, 1), "X": order[0], "Y": order[1]}
        print(no, name, f"{int(t0 // 60)}:{t0 % 60:04.1f}", flush=True)
    (OUT / "answer_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    {"run": run, "clips": clips}[sys.argv[1]]()

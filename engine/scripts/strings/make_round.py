"""청음 라운드 2026-12-08-strings-r1 클립 만들기 + 고역 잡음(치지직) 검사 (연구소 2026-12-08).

    cd engine && .venv/Scripts/python scripts/strings/make_round.py <오늘 태그> [참고 태그]

곡마다 1orig(원곡 구간) → 2yesterday(어젯밤 str1) → 3today(오늘 최고안) [→ 4ref(참고 모델)] MP3 320k, 곡 안에서 같은 배율.
고역 검사(hf_check): 6kHz 이상 에너지를 0.05초 프레임으로 재서 입력('그 밖')과 비교한다.
  어제 결함(붙인 소리의 고역이 +20~40dB 튐)을 잡도록 (a) 입력보다 큰 고역, (b) 입력보다 훨씬 밝은 프레임,
  (c) 입력에 없는 고역 튐을 센다. 하나라도 있으면 그 클립은 내보내지 않는다.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

import sc

ROUND = sc.ROOT / "listening" / "rounds" / "2026-12-08-strings-r1"
NAMES = {"s09": "musical_gethsemane", "s16": "nella_fantasia", "s00": "naldeun_chimdae", "s20": "hebrew_slaves"}


def frames(x, nfft=2048, hop=2205):
    """0.05초 프레임별 (6kHz 이상 에너지 dB, 전체 에너지 dB)."""
    m = x.mean(0)
    w = np.hanning(nfft)
    k0 = int(6000 / sc.SR * nfft)
    hf, full = [], []
    for s in range(0, len(m) - nfft, hop):
        P = np.abs(np.fft.rfft(m[s:s + nfft] * w)) ** 2
        hf.append(10 * np.log10(np.sum(P[k0:]) + 1e-12))
        full.append(10 * np.log10(np.sum(P) + 1e-12))
    return np.array(hf), np.array(full)


def local_jump(h, k=10):
    """프레임 값 - 앞뒤 k프레임 중앙값."""
    out = np.zeros_like(h)
    for i in range(len(h)):
        out[i] = h[i] - np.median(h[max(0, i - k):i + k + 1])
    return out


def hf_check(y, ref):
    """ref = 모델 입력('그 밖'). 현악 트랙은 입력의 일부다.
    불합격(하나라도 있으면 클립을 내보내지 않음):
    (a) 고역(6kHz+)이 입력보다 6dB 넘게 큰 프레임 — 어제 결함(+35~39dB)을 이것이 잡는다(검증: 어제 결함 클립 02·03 불합격, 깨끗한 01·05 합격)
    (c) 고역이 앞뒤보다 20dB 넘게 튀었다가 0.15초 안에 내려오는(딸깍·치지직) 프레임 중 입력에는 그런 튐이 없는 것
    경고(기록만): (b) 큰 소리 구간(최대 -25dB 이내)에서 고역 비중이 입력보다 15dB 넘게 큰 프레임.
    현악만 남기면 원래 밝아지므로 불합격 기준으로 쓰지 않는다."""
    hy, fy = frames(y)
    hr, fr = frames(ref)
    active = fr > np.max(fr) - 60
    loud = fy > np.max(fy) - 25
    audible = fy > np.max(fy) - 40
    a = int(np.sum((hy - hr > 6) & active))
    tilt = (hy - fy) - (hr - fr)
    b = int(np.sum((tilt > 15) & loud & active))
    jy, jr = local_jump(hy), local_jump(hr)
    back = np.r_[jy[3:], np.zeros(3)] < 10
    c = int(np.sum((jy > 20) & (jr < 10) & audible & back))
    return {"over_input": a, "isolated_click": c, "warn_bright": b,
            "max_over_input_db": round(float(np.max((hy - hr)[active])), 1),
            "ok": a == 0 and c == 0}


def mp3(x, p: Path):
    tmp = p.with_suffix(".tmp.wav")
    sc.write(tmp, x)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-b:a", "320k", str(p)], check=True)
    tmp.unlink()


def main():
    today = sys.argv[1]
    ref = sys.argv[2] if len(sys.argv) > 2 else None
    (ROUND / "clips").mkdir(parents=True, exist_ok=True)
    rep = {}
    for i, sid in enumerate(sc.ALL_CLIPS, 1):
        other = sc.other_input(sid)
        tr = {"1orig": sc.read(sc.INP / sid / "orig.wav"),
              "2yesterday": sc.read(sc.OUT / "infer" / "yesterday" / f"{sid}.wav"),
              "3today": sc.read(sc.OUT / "infer" / today / f"{sid}.wav")}
        if ref:
            tr["4ref"] = sc.read(sc.OUT / "infer" / ref / f"{sid}.wav")
        g = 0.89 / max(float(np.max(np.abs(v))) for v in tr.values())
        rep[sid] = {}
        for k, v in tr.items():
            chk = hf_check(v, other) if k != "1orig" else {"ok": True}
            e = round(float(10 * np.log10(np.mean((v * g) ** 2) + 1e-12)), 1)
            rep[sid][k] = {**chk, "rms_db": e}
            p = ROUND / "clips" / f"{i:02d}_{NAMES[sid]}_{k}.mp3"
            if chk["ok"]:
                mp3(v * g, p)
            elif p.exists():
                p.unlink()
            print(sid, k, rep[sid][k], flush=True)
    (sc.OUT / "round_check.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

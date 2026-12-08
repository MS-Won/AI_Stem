"""악기 청취 라운드: 6s(또는 str5) vs 우리 모델, Stem 7트랙 r1과 같은 4곡 같은 30초 (연구소 2026-12-09).

    cd engine && .venv/Scripts/python scripts/inst/make_round.py piano models/research_ft/pno1/keep_XXXXX.pt
    task = piano | guitar | strings

입력은 r1 때 잘라 둔 30초(out/research/stem7/<sid>/):
- piano·guitar: 우리 모델 입력 = '02_지금_그밖'(지금 Stem의 그 밖 + 보컬 찌꺼기), 비교 = 6s의 03_피아노 / 04_기타(복구 MR 전체에서 뽑은 것)
- strings: 입력 = 6s 그 밖(= 05_현악 + 06_새_그밖, r1의 str5 입력과 같음), 비교 = 05_현악(str5)
출력: out/research/<task>/round/<sid>/*.wav, 휴대폰용 MP3 out/research/<task>/send/<곡>_N_*.mp3 (커밋 안 함)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

if "--cpu" in sys.argv:
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    sys.argv.remove("--cpu")
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import idata as D  # noqa: E402
import ft_common as F  # noqa: E402

ST7 = F.ENGINE / "out" / "research" / "stem7"
SONGS = {"s01": ("보헤미안랩소디", "2:49"), "s16": ("NellaFantasia", "2:09"), "s00": ("낡은침대", "0:21"), "s17": ("RaiseYouUp", "2:04")}
LABEL = {"piano": ("피아노", "03_피아노"), "guitar": ("기타", "04_기타"), "strings": ("현악", "05_현악")}


def rd(p):
    x, sr = sf.read(str(p), dtype="float32", always_2d=True)
    return x.T


def wr(p, y):
    p.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(p), np.clip(y, -1, 1).T, D.SR, subtype="PCM_16")


def db(x):
    return round(10 * np.log10(max(float(np.mean(x ** 2)), 1e-12)), 1)


def main():
    task, ck = sys.argv[1], sys.argv[2]
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if dev == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.2, 0)
    name, ref_file = LABEL[task]
    m = F.build_model()
    m.load_state_dict(torch.load(F.ENGINE / ck, map_location="cpu", weights_only=False)["model"])
    m = m.to(dev).eval()
    out = F.ENGINE / "out" / "research" / task
    log = {"ckpt": ck}
    for sid, (song, start) in SONGS.items():
        d = ST7 / sid
        mr = rd(d / "01_MR(반주 전체).wav")
        if task == "strings":
            x = rd(d / "05_현악.wav") + rd(d / "06_새_그밖(나머지).wav")
        else:
            x = rd(d / "02_지금_그밖.wav")
        ref = rd(d / f"{ref_file}.wav")
        y = F.separate_vocals(m, x, device=dev)[:, : x.shape[1]]
        refname = "str5현악" if task == "strings" else f"6s{name}"
        files = {f"1_반주": mr, f"2_{refname}": ref, f"3_우리{name}": y}
        for k, v in files.items():
            w = out / "round" / sid / f"{k}.wav"
            wr(w, v)
            dst = out / "send" / f"{song}_{start.replace(':', '')}_{k}.mp3"
            dst.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(w), "-b:a", "320k", str(dst)], check=True)
        # 2초 단위 크기(반주 대비 dB): 어디를 들을지 고르는 데 씀
        L = []
        for t in range(0, x.shape[1] // D.SR - 1, 2):
            a, b = t * D.SR, (t + 2) * D.SR
            r0 = db(mr[:, a:b])
            L.append({"t": f"0:{t:02d}", "ref": round(db(ref[:, a:b]) - r0, 1), "ours": round(db(y[:, a:b]) - r0, 1)})
        log[sid] = {"song": song, "start": start, "ref": round(db(ref) - db(mr), 1), "ours": round(db(y) - db(mr), 1), "per2s": L}
        print(sid, song, log[sid]["ref"], log[sid]["ours"], flush=True)
    (out / "round" / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

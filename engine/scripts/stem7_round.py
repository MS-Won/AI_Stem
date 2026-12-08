"""Stem 7트랙(보컬/드럼/베이스/피아노/기타/현악/그 밖) 청취 라운드 (기획실 2026-12-09, 연구 전용).

    cd engine && .venv/Scripts/python scripts/stem7_round.py s01 s16 s00 s17

입력 = 운영 엔진이 만든 복구 MR(out/listening/<sid>/A_mr.wav). enqueue 안 함, 운영 워커와 GPU 나눔.
1) htdemucs(지금 Stem) → 지금 '그 밖'   2) htdemucs_6s → 드럼·베이스·피아노·기타·그 밖
3) 6s의 그 밖 → str5(현악 연구 모델) → 현악, 남은 것 = 그 밖(6s 보컬 찌꺼기 포함, 합 = 복구 MR).
곡마다 피아노·기타·현악이 가장 잘 들리는 30초를 골라 MP3로 낸다. 출력 out/research/stem7/<sid>/, 휴대폰용 out/research/stem7/send/.
피아노·기타(htdemucs_6s)는 가중치 라이선스 비상업 가능성 → 운영 반영은 Beta 한정 + 법무 결론 뒤.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "strings"))
sys.path.insert(0, str(HERE))
import sc  # noqa: E402

OUT = sc.ENGINE / "out" / "research" / "stem7"
WIN = 30


def db(x):
    return 10 * np.log10(max(float(np.mean(x ** 2)), 1e-12))


def pick_window(mr, parts):
    """1초 단위로 30초 창을 훑어 피아노·기타·현악이 MR 대비 가장 큰(각 -30~0dB로 자른 합) 곳."""
    n = mr.shape[1] // sc.SR
    best, bt = -1e9, 0
    for t in range(0, max(1, n - WIN), 1):
        a, b = t * sc.SR, (t + WIN) * sc.SR
        ref = db(mr[:, a:b])
        if ref < -40:
            continue
        s = sum(min(0, max(-30, db(p[:, a:b]) - ref)) for p in parts)
        if s > best:
            best, bt = s, t
    return bt


def mp3(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-b:a", "320k", str(dst)], check=True)


def main():
    sc.cap_gpu(0.45)
    from round2_build import free, no_checksum_sep, sep_all_stems
    from eval_strings import runner
    sids = sys.argv[1:]
    mrs = {sid: sc.read(sc.ENGINE / "out" / "listening" / sid / "A_mr.wav") for sid in sids}
    st4, st6 = {}, {}
    raw = no_checksum_sep("htdemucs.yaml", OUT / "_work")
    for sid in sids:
        st4[sid] = sep_all_stems(raw, mrs[sid], OUT / "_work")
        print(sid, "htdemucs", flush=True)
    del raw
    free()
    raw = no_checksum_sep("htdemucs_6s.yaml", OUT / "_work")
    for sid in sids:
        st6[sid] = sep_all_stems(raw, mrs[sid], OUT / "_work")
        print(sid, "htdemucs_6s", sorted(st6[sid]), flush=True)
    del raw
    free()
    f, _m = runner("ckpt:models/research_ft/str5/keep_14000.pt")
    log = {}
    for sid in sids:
        mr, s6 = mrs[sid], st6[sid]
        strings = f(np.ascontiguousarray(s6["other"]))[:, : mr.shape[1]]
        tracks = {"drums": s6["drums"], "bass": s6["bass"], "piano": s6["piano"], "guitar": s6["guitar"], "strings": strings}
        tracks["other"] = mr - sum(tracks.values())
        t0 = pick_window(mr, [tracks["piano"], tracks["guitar"], tracks["strings"]])
        a, b = t0 * sc.SR, (t0 + WIN) * sc.SR
        ref = db(mr[:, a:b])
        log[sid] = {"start": f"{t0 // 60}:{t0 % 60:02d}", **{k: round(db(v[:, a:b]) - ref, 1) for k, v in tracks.items()},
                    "now_other": round(db(st4[sid]["other"][:, a:b] + st4[sid].get("vocals", 0 * mr)[:, a:b]) - ref, 1)}
        print(sid, log[sid], flush=True)
        d = OUT / sid
        orig = sc.read(d / "orig.wav") if (d / "orig.wav").exists() else None
        files = {"01_MR(반주 전체)": mr, "02_지금_그밖": st4[sid]["other"] + st4[sid].get("vocals", 0 * mr),
                 "03_피아노": tracks["piano"], "04_기타": tracks["guitar"], "05_현악": tracks["strings"],
                 "06_새_그밖(나머지)": tracks["other"], "07_드럼": tracks["drums"], "08_베이스": tracks["bass"]}
        for name, y in files.items():
            w = d / f"{name}.wav"
            sc.write(w, y[:, a:b])
            mp3(w, OUT / "send" / f"{sid}_{name}.mp3")
        _ = orig
    (OUT / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

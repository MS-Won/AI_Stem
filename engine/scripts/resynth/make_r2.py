"""청취 라운드 2026-12-09-strings-fill-r2: 6(지금 MR) vs 11v2(원곡 현악으로 빈 구간 채움, 음량 중립) (연구소 2026-12-09).

    cd engine && .venv/Scripts/python scripts/resynth/make_r2.py s00:134 s09:111 s16 s20 s02 s10 s15
곡:시작초를 주면 그 30초, 시작초가 없으면 현악 빈 구간(원곡 현악 vs MR 현악 10dB+)이 가장 많은 30초를 고른다.
곡마다 0orig(참고) / 6mr_now / 11fill 을 같은 배율로 MP3 320k. 검사: 6kHz+ 원곡 대비 +6dB 프레임 0, 딸깍 ≤ 6번+2, 피크 -1dBFS 이하.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "strings"))
import core  # noqa: E402
from core import SR  # noqa: E402
from fill_v2 import OUT, fill_v2, gap_report, gaps_cheap, iou, read  # noqa: E402

ROOT = HERE.parents[2]
ROUND = ROOT / "listening" / "rounds" / "2026-12-09-strings-fill-r2"
NAMES = {"s00": "naldeun_chimdae", "s09": "musical_gethsemane", "s16": "nella_fantasia_live", "s20": "hebrew_slaves",
         "s02": "circle_of_life", "s10": "nuga_joeinlinga", "s15": "do_you_hear_the_people_sing", "s08": "seasons_of_love",
         "s18": "worship_urigajureul"}


def write(p, y):
    import soundfile as sf
    p.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(p), np.clip(y, -1, 1).T, SR, subtype="PCM_16")


def mp3(x, p):
    tmp = p.with_suffix(".tmp.wav")
    write(tmp, x)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-b:a", "320k", str(p)], check=True)
    tmp.unlink()


def mp3_peak_db(p):
    import soundfile as sf
    x, _ = sf.read(str(p), dtype="float32")
    return float(20 * np.log10(np.max(np.abs(x)) + 1e-9))


def main():
    from make_round import hf_check
    (ROUND / "clips").mkdir(parents=True, exist_ok=True)
    rep = {}
    for no, arg in enumerate(sys.argv[1:], 1):
        sid, _, ts = arg.partition(":")
        d = OUT / sid
        mstr_f, ostr_f = read(d / "strings.wav"), read(d / "orig_strings.wav")
        gaps_all = [g[:2] for g in core.find_gaps_vs_orig(mstr_f, ostr_f, [])]
        dur = mstr_f.shape[1] / SR
        if ts:
            t0 = float(ts)
        else:
            best, bs = 0.0, -1.0
            for c in np.arange(0, dur - 30, 1.0):
                s = sum(max(0.0, min(ge, c + 27) - max(gs, c + 3)) for gs, ge in gaps_all)
                if s > bs:
                    best, bs = float(c), s
            t0 = best
        a0, a1 = int(t0 * SR), int((t0 + 30) * SR)
        mr = read(d / "mr.wav")[:, a0:a1]
        orig = read(d / "orig.wav")[:, a0:a1]
        gaps = [[max(0.0, gs - t0), min(30.0, ge - t0)] for gs, ge in gaps_all if ge > t0 and gs < t0 + 30]
        t = time.perf_counter()
        # 곡 전체로 채운 뒤 잘라도 되지만, 30초 창 앞뒤 2초 여유를 두고 계산(경사·STFT 가장자리)
        b0, b1 = max(0, a0 - 2 * SR), min(mstr_f.shape[1], a1 + 2 * SR)
        off = (a0 - b0) / SR
        gw = [[gs + off, ge + off] for gs, ge in gaps]
        y, info = fill_v2(read(d / "mr.wav")[:, b0:b1], read(d / "orig.wav")[:, b0:b1], mstr_f[:, b0:b1], ostr_f[:, b0:b1], gw)
        y = y[:, a0 - b0:a0 - b0 + mr.shape[1]]
        cpu_s = round(time.perf_counter() - t, 2)
        r = gap_report("11v2", y, mr, orig, gaps)
        # 싼 판(MR 분리 없음): 빈 구간도 MR 분리 없이 찾고, 채움도 |원곡 현악|-|MR| 로. 청취 파일은 안 만들고 수치만 비교
        t = time.perf_counter()
        mrb, ob, osb = read(d / "mr.wav")[:, b0:b1], read(d / "orig.wav")[:, b0:b1], ostr_f[:, b0:b1]
        gc = gaps_cheap(mrb, osb)
        yc, _ = fill_v2(mrb, ob, None, osb, gc, cheap=True)
        yc = yc[:, a0 - b0:a0 - b0 + mr.shape[1]]
        cheap_cpu = round(time.perf_counter() - t, 2)
        gcc = [[max(0.0, a - off), min(30.0, b - off)] for a, b in gc if b - off > 0 and a - off < 30]
        idx = np.concatenate([np.arange(int(a * SR), int(b * SR)) for a, b in gaps]) if gaps else np.arange(0)
        dd = (round(float(10 * np.log10(np.mean((yc - y)[:, idx] ** 2) / (np.mean((y - mr)[:, idx] ** 2) + 1e-12) + 1e-12)), 1)
              if len(idx) else None)
        cheap = {"gaps": [[round(a, 2), round(b, 2)] for a, b in gcc], "iou_vs_v2": iou(gaps, gcc),
                 "diff_vs_v2_rel_added_db": dd, "report": gap_report("cheap", yc, mr, orig, gcc), "cpu_s_34s": cheap_cpu}
        tracks = {"0orig": orig, "6mr_now": mr, "11fill": y}
        g = 0.84 / max(float(np.max(np.abs(v))) for v in tracks.values())
        clips = {}
        for k, v in tracks.items():
            chk = hf_check(v, orig) if k != "0orig" else {"over_input": 0, "max_over_input_db": None}
            cy, cr = core.click_count(v), core.click_count(mr if k != "0orig" else orig)
            ok = chk["over_input"] == 0 and cy <= cr + 2
            p = ROUND / "clips" / f"{no:02d}_{NAMES.get(sid, sid)}_{k}.mp3"
            if ok:
                mp3(v * g, p)
                pk = mp3_peak_db(p)
                if pk > -1.0:  # MP3 넘침이면 낮춰 다시
                    mp3(v * g * 10 ** ((-1.1 - pk) / 20), p)
                    pk = mp3_peak_db(p)
            elif p.exists():
                p.unlink()
            clips[k] = {"ok": ok, "over_orig": chk["over_input"], "max_over_orig_db": chk["max_over_input_db"],
                        "clicks": cy, "clicks_ref": cr, "peak_db": round(pk, 2) if ok else None}
        rep[f"{no:02d}_{sid}"] = {"window": [t0, t0 + 30], "gaps_clip": [[round(a, 2), round(b, 2)] for a, b in gaps],
                                  "gap_total_s": round(sum(b - a for a, b in gaps), 1), "report": r, "fill_info": info,
                                  "fill_cpu_s_34s": cpu_s, "cheap": cheap, "clips": clips}
        print(no, sid, json.dumps(rep[f"{no:02d}_{sid}"], ensure_ascii=False), flush=True)
    (OUT / "r2_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

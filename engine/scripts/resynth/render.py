"""재연주 실험 4단계: 방식 A/B/C 렌더, 빈 구간 채운 MR, 닮음 측정, 청취 클립 (연구소 2026-12-09, 연구 전용).

    cd engine && .venv/Scripts/python scripts/resynth/render.py s00 s09

- 샘플·음색 학습은 **청취 창(30초) 밖의 노트만** 쓴다(창 안 원래 노트를 그대로 재생해 닮음 점수가 부풀지 않게).
- 닮음 측정: 창 안, 빈 구간 아닌, 악기가 소리 내는 프레임에서 재연주 vs 실제 분리 트랙.
  mel_shape(프레임별 평균 뺀 log-mel 차, dB), ltas(장기 평균 스펙트럼 차, dB), mfcc(1~12 거리). 모두 작을수록 닮음.
출력: out/research/resynth/<sid>/render/*.wav, metrics.json, listening/rounds/2026-12-09-strings-resynth-r1/clips/*.mp3
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "strings"))
import core  # noqa: E402
from core import SR  # noqa: E402

ENGINE = HERE.parents[1]
ROOT = ENGINE.parent
OUT = ENGINE / "out" / "research" / "resynth"
VSCO_DIR = ENGINE / "out" / "vsco"
ROUND = ROOT / "listening" / "rounds" / "2026-12-09-strings-resynth-r1"
NAMES = {"s00": "naldeun_chimdae", "s09": "musical_gethsemane"}


def read(p):
    x, sr = sf.read(str(p), dtype="float32", always_2d=True)
    return x.T


def write(p, y):
    p.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(p), np.clip(y, -1, 1).T, SR, subtype="PCM_16")


def mp3(x, p: Path):
    tmp = p.with_suffix(".tmp.wav")
    write(tmp, x)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-b:a", "320k", str(p)], check=True)
    tmp.unlink()


def frame_mask(stem_w, gaps_w, hop=1024):
    m = stem_w.mean(0)
    n = 1 + len(m) // hop
    e = np.array([np.sqrt(np.mean(m[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    db = 20 * np.log10(e)
    act = db > db.max() - 30
    t = np.arange(n) * hop / SR
    ing = np.zeros(n, bool)
    for gs, ge in gaps_w:
        ing |= (t > gs - 0.3) & (t < ge + 0.3)
    return act & ~ing


def logmel(x, hop=1024):
    S = librosa.feature.melspectrogram(y=x.mean(0), sr=SR, n_fft=4096, hop_length=hop, n_mels=64, fmin=40, fmax=16000)
    return 10 * np.log10(S + 1e-10)


def similarity(y, ref, mask):
    A, B = logmel(y), logmel(ref)
    n = min(A.shape[1], B.shape[1], len(mask))
    A, B, m = A[:, :n], B[:, :n], mask[:n]
    if m.sum() < 5:
        return None
    a, b = A[:, m], B[:, m]
    shape = float(np.mean(np.sqrt(np.mean(((a - a.mean(0)) - (b - b.mean(0))) ** 2, 0))))
    la = 10 * np.log10(np.mean(10 ** (a / 10), 1))
    lb = 10 * np.log10(np.mean(10 ** (b / 10), 1))
    ltas = float(np.sqrt(np.mean(((la - la.mean()) - (lb - lb.mean())) ** 2)))
    ma = librosa.feature.mfcc(S=a, n_mfcc=13)[1:]
    mb = librosa.feature.mfcc(S=b, n_mfcc=13)[1:]
    mf = float(np.mean(np.linalg.norm(ma - mb, axis=0)))
    # 시간 따라 크기가 같이 움직이나(셈여림·노트 맞음): 프레임 에너지 상관
    ea, eb = np.log10(np.sum(10 ** (a / 10), 0)), np.log10(np.sum(10 ** (b / 10), 0))
    cor = float(np.corrcoef(ea, eb)[0, 1])
    return {"mel_shape_db": round(shape, 2), "ltas_db": round(ltas, 2), "mfcc": round(mf, 1), "env_corr": round(cor, 3)}


def rms(x):
    return float(np.sqrt(np.mean(x ** 2) + 1e-12))


def gap_weight(n, gaps_w, ramp=0.12):
    t = np.arange(n) / SR
    w = np.zeros(n, np.float32)
    for gs, ge in gaps_w:
        a = np.clip((t - (gs - ramp)) / ramp, 0, 1)
        b = np.clip(((ge + ramp) - t) / ramp, 0, 1)
        w = np.maximum(w, np.minimum(a, b))
    return 0.5 - 0.5 * np.cos(np.pi * w)


def hf_cap(y, ref, f0=5500.0, margin_db=3.0):
    """고역 상한: 5.5kHz 이상 띠의 프레임 에너지가 원곡(ref)보다 margin_db 아래를 넘지 않게 그 띠만 깎는다.
    재연주 소리가 원곡보다 밝아 치지직 검사(원곡 대비 +6dB)에 걸리는 것을 막는 안전장치. 합성한 트랙에만 쓴다."""
    nfft, hop = 2048, 512
    Y, w = core.lstft(y, nfft, hop)
    R, _ = core.lstft(ref, nfft, hop)
    k0 = int(f0 / SR * nfft)
    ey = np.sum(np.abs(Y[:, :, k0:]) ** 2, axis=(0, 2)) + 1e-12
    er = np.sum(np.abs(R[:, :, k0:]) ** 2, axis=(0, 2)) + 1e-12
    g = np.minimum(1.0, np.sqrt(er / ey) * 10 ** (-margin_db / 20))
    g = np.minimum.reduce([g, np.r_[g[1:], g[-1]], np.r_[g[0], g[:-1]]])  # 앞뒤 프레임 최소(빠른 튐 대비)
    Y[:, :, k0:] *= g[None, :, None]
    return core.listft(Y, w, y.shape[1], nfft, hop), float(np.min(g))


def main():
    from make_round import hf_check
    (ROUND / "clips").mkdir(parents=True, exist_ok=True)
    allrep = {}
    for no, arg in enumerate(sys.argv[1:], 1):
        sid, ts = arg.split(":")
        d = OUT / sid
        plan = json.loads((d / "plan.json").read_text(encoding="utf-8"))
        t0, t1 = float(ts), float(ts) + 30.0
        a0, a1 = int(t0 * SR), int(t1 * SR)
        orig = read(d / "orig.wav")[:, a0:a1]
        mr = read(d / "mr.wav")[:, a0:a1]
        rep = {"window": [t0, t1], "inst": {}}
        solo = {}
        fills_best = {}
        for inst in ("strings", "piano", "guitar"):
            P = plan["inst"][inst]
            stem_full = read(d / f"{inst}.wav")
            stem = stem_full[:, a0:a1]
            ostem = read(d / f"orig_{inst}.wav")[:, a0:a1]  # 빈 구간 크기 기준(원곡에서 뽑은 같은 악기)
            notes = json.loads((d / f"notes_{inst}.json").read_text())
            gaps = P["gaps"]
            gaps_w = [[gs - t0, ge - t0] for gs, ge in gaps if ge > t0 and gs < t1]
            # 학습용 노트 = 창 밖 + 빈 구간 아님
            learn_notes = [n for n in notes if n[1] < t0 - 0.5 or n[0] > t1 + 0.5]
            sampler = core.SelfSampler(inst, stem_full, learn_notes, gaps)
            hm = core.HarmonicModel(inst, sampler.learn)
            rens = {"A": sampler, "B": hm}
            if inst in ("strings", "piano"):
                rens["C"] = core.VSCO(inst, VSCO_DIR)
            # 창 안 연주할 노트 = 빈 구간 밖 원래 노트 + 채운 노트
            keep = [n + ["orig"] for n in notes if n[1] > t0 - 0.5 and n[0] < t1 and not core.overlaps(n, gaps)]
            fills = [f for f in P["fills"] if f[1] > t0 and f[0] < t1]
            mask = frame_mask(stem, gaps_w)
            irep = {"n_samples_pitches": len(sampler.pitches), "n_learn_notes": hm.n_learn,
                    "learned_attack_s": round(hm.attack, 3), "learned_decay_db_s": round(hm.decay, 1),
                    "gaps_in_window": gaps_w, "fills_in_window": fills,
                    "infos": [i for i in P["infos"] if i["gap"][1] > t0 and i["gap"][0] < t1], "methods": {}}
            rens["S"] = core.SineBaseline(inst)
            # 음색 보정(EQ) 학습 창: 청취 창에서 5초 넘게 떨어진 30초 중 악기 트랙이 가장 큰 곳(청취 창은 안 씀)
            e_full = core.env_db(stem_full)
            best_c, be = None, -1e9
            for c0 in np.arange(0, stem_full.shape[1] / SR - 30, 2.0):
                if c0 + 30 > t0 - 5 and c0 < t1 + 5:
                    continue
                v = float(np.mean(10 ** (e_full[int(c0 / core.HOP):int((c0 + 30) / core.HOP)] / 10)))
                if v > be:
                    best_c, be = float(c0), v
            c0, c1 = best_c, best_c + 30
            cstem = stem_full[:, int(c0 * SR):int(c0 * SR) + int(30 * SR)]
            cgaps = [[gs - c0, ge - c0] for gs, ge in gaps if ge > c0 and gs < c1]
            ckeep = [n + ["orig"] for n in notes if n[1] > c0 - 0.5 and n[0] < c1 and not core.overlaps(n, gaps)]
            cmask = np.repeat(frame_mask(cstem, cgaps), 1024)[: cstem.shape[1]]
            cmask = np.pad(cmask, (0, cstem.shape[1] - len(cmask))).astype(bool)
            irep["eq_window"] = [c0, c1]
            for k, r in rens.items():
                eq = np.zeros(len(core.THIRD) - 1)
                if k != "S":
                    cr, _ = core.render_notes(r, ckeep, c0, c1)
                    cr = core.follow_level(cr[:, :cstem.shape[1]], cstem, cgaps)
                    eq = np.clip(core.band_ltas(cstem, cmask) - core.band_ltas(cr, cmask), -15, 15)
                    eq = np.convolve(np.pad(eq, 1, mode="edge"), np.ones(3) / 3, "valid")
                    eq -= np.mean(eq)
                full_raw, shift = core.render_notes(r, keep + fills, t0, t1)
                full_raw = core.follow_level(full_raw[:, :stem.shape[1]], stem, gaps_w, gap_target=ostem)
                sim_raw = similarity(full_raw, stem, mask)
                full = core.follow_level(core.apply_eq(full_raw, eq), stem, gaps_w, gap_target=ostem)
                gw_all = full * gap_weight(full.shape[1], gaps_w)
                g = 1.0
                sim = similarity(full, stem, mask)
                irep["methods"][k] = {"similarity": sim, "similarity_before_eq": sim_raw, "eq_db": [round(float(v), 1) for v in eq],
                                      "mean_pitch_shift_semitones": round(shift, 2)}
                if k == "S":
                    continue
                write(d / f"render_{int(t0)}" / f"{inst}_{k}_solo.wav", full)
                write(d / f"render_{int(t0)}" / f"{inst}_{k}_gapfill.wav", gw_all)
                solo[(inst, k)] = full
                fills_best[(inst, k)] = gw_all
                print(sid, inst, k, "eq", sim, "raw", sim_raw, "shift", round(shift, 2), flush=True)
            # A2: 구간 이어 붙이기(빈 구간 채움 전용)
            cf = core.ConcatFill(inst, stem_full, notes, gaps)
            yc, cinfo = core.render_concat(cf, fills, t0, t1)
            yc = core.follow_level(yc[:, :stem.shape[1]], stem, gaps_w, gap_target=ostem)
            fills_best[(inst, "A2")] = yc * gap_weight(yc.shape[1], gaps_w)
            write(d / f"render_{int(t0)}" / f"{inst}_A2_gapfill.wav", fills_best[(inst, "A2")])
            irep["concat"] = cinfo
            irep["stem_rms_db"] = round(20 * np.log10(rms(stem)), 1)
            rep["inst"][inst] = irep
            solo[(inst, "stem")] = stem
        # 빈 구간 채운 MR
        # 악기별 최선 방식 = 가짜 빈 구간 시험(fakegap.json)에서 음색 차(mel_shape)가 가장 작은 방식
        best = {i: "A2" for i in ("strings", "piano", "guitar")}
        fgp = d / "fakegap.json"
        if fgp.exists():
            fg = json.loads(fgp.read_text(encoding="utf-8"))
            for i in best:
                sm = fg.get(i, {}).get("summary") or {}
                c = {k: v["mel_shape_db"] for k, v in sm.items() if v and k in ("A", "A2", "B", "C")}
                if c:
                    best[i] = min(c, key=c.get)
        rep["best_method"] = best
        mr_A2 = mr + fills_best[("strings", "A2")]
        mr_str = mr + fills_best[("strings", "A")]
        mr_str_B = mr + fills_best[("strings", "B")]
        mr_all = mr + sum(fills_best[(i, best[i])] for i in ("strings", "piano", "guitar"))
        # A1을 지키는 대안: 원곡에서 뽑은 현악(합창 밑)으로 빈 구간만 바꿔 끼움(생성 없음)
        os_ = read(d / "orig_strings.wav")[:, a0:a1]
        gws = [[gs - t0, ge - t0] for gs, ge in plan["inst"]["strings"]["gaps"] if ge > t0 and gs < t1]
        w = gap_weight(mr.shape[1], gws)
        mr_orig = mr + w * (os_ - solo[("strings", "stem")])
        tracks = {
            "1orig": orig, "2strings": solo[("strings", "stem")], "3resynthA": solo[("strings", "A")],
            "4resynthB": solo[("strings", "B")], "5vsco": solo[("strings", "C")], "6mr_now": mr,
            "7mr_filled_strA2": mr_A2, "8mr_filled_strA": mr_str, "9mr_filled_strB": mr_str_B,
            "10mr_filled_all": mr_all, "11mr_fill_from_orig": mr_orig,
            "12piano_stem": solo[("piano", "stem")], "13piano_A": solo[("piano", "A")],
            "14guitar_stem": solo[("guitar", "stem")], "15guitar_A": solo[("guitar", "A")],
        }
        # 음량: 전체 믹스 묶음(원곡·MR들)은 한 배율, 단독 트랙 묶음은 원곡 크기에 맞춘 한 배율(악기 트랙끼리 비교 가능)
        mixk = [k for k in tracks if "orig" == k[1:] or "mr" in k]
        solok = [k for k in tracks if k not in mixk]
        gm = 0.84 / max(float(np.max(np.abs(tracks[k]))) for k in mixk)
        gs_ = min(rms(orig) / max(rms(tracks[k]) for k in solok), 0.84 / max(float(np.max(np.abs(tracks[k]))) for k in solok))
        rep["clip_gain"] = {"mix_db": round(20 * np.log10(gm), 1), "solo_db": round(20 * np.log10(gs_), 1)}
        rep["clips"] = {}
        refs = {"2strings": read(d / "ht_other.wav")[:, a0:a1], "12piano_stem": mr, "14guitar_stem": mr}
        stem_of = {"3": "strings", "4": "strings", "5": "strings", "13": "piano", "15": "guitar"}
        synth = {"3resynthA", "4resynthB", "5vsco", "7mr_filled_strA2", "8mr_filled_strA", "9mr_filled_strB",
                 "10mr_filled_all", "13piano_A", "15guitar_A"}
        rep["hf_cap_min_gain"] = {}
        for k in list(tracks):
            if k in synth:
                tracks[k], gmin = hf_cap(tracks[k], orig)
                rep["hf_cap_min_gain"][k] = round(20 * np.log10(gmin + 1e-9), 1)
        for k, v in tracks.items():
            # (a) 고역(6kHz+)이 원곡보다 6dB 넘게 큰 프레임 = 불합격(어제 치지직 검사와 같은 기준)
            chk = hf_check(v, orig) if k != "1orig" else {"ok": True}
            chk = {"over_orig": chk.get("over_input", 0), "max_over_orig_db": chk.get("max_over_input_db")}
            # (b) 표본 단위 딸깍: 기준 트랙보다 많으면 불합격
            import re
            pre = re.match(r"\d+", k).group(0)
            if k == "1orig":
                ref = orig
            elif k in refs:
                ref = refs[k]
            elif pre in stem_of:
                ref = solo[(stem_of[pre], "stem")]
            else:
                ref = mr
            cy, cr = core.click_count(v), core.click_count(ref)
            chk.update({"clicks": cy, "clicks_ref": cr})
            chk["ok"] = (chk["over_orig"] == 0) and (cy <= cr + 2)
            g = gm if k in mixk else gs_
            p = ROUND / "clips" / f"{no:02d}_{NAMES[sid]}_{k}.mp3"
            if chk["ok"]:
                mp3(v * g, p)
            elif p.exists():
                p.unlink()
            rep["clips"][k] = chk
            print(sid, k, chk, flush=True)
        allrep[sid] = rep
        (d / f"metrics_{int(t0)}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()

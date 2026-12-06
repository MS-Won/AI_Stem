"""청음 라운드 separation-r2: 분리만 바꾸고 뒷단은 운영과 똑같이 돌린 완성 MR (연구소 2026-12-07).

    cd engine && .venv/Scripts/python scripts/round2_build.py sep      # 곡 전체 분리(GPU, 캐시)
    cd engine && .venv/Scripts/python scripts/round2_build.py mr       # 후보별 완성 MR(잔여 감쇄 = Kim 재분리, GPU)
    cd engine && .venv/Scripts/python scripts/round2_build.py clips    # 블라인드 X/Y 클립 + 정답표(engine/out에만)

후보(분리 단계 → 그 뒤는 운영 worker와 같음: strength 1.0, avg, 음량 보정 6dB, 잔여 -30dB(Kim), finalize_pair)
  NOW  : 반주 = avg(Kim, HQ4), 보컬 = avg(Kim, HQ4)          + A1 투영(반주 칸마다 |반주| <= |원곡|)
  FULL : 반주 = Gabox fullness v3, 보컬 = 그 모델 보컬           + A1
  MIX  : 반주 = avg(fullness v3, Kim), 보컬 = avg               + A1  (누출 절충안)
  BASS : NOW 반주의 저역(100~320Hz 교차)을 B1(htdemucs 드럼+베이스 + other 위 Kim)로, 3초 평활 볼륨 보정 + A1
운영 모델 파일은 읽기만 한다(no_checksum). Kim/HQ4 분리는 out/listening/<sid>/stems_cache 를 읽기만 한다.
"""
from __future__ import annotations

import argparse
import gc
import json
import random
import sys
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrengine.audio_io import SR, load_audio, write_wav  # noqa: E402
from mrengine.ensemble import ensemble  # noqa: E402
from mrengine.loudness import restore_section_loudness  # noqa: E402
from mrengine.pipeline import finalize_pair  # noqa: E402
from mrengine.residual import scan_and_reduce  # noqa: E402
from mrengine.restore import restore_choir  # noqa: E402
from mrengine.sections import detect_vocal_sections  # noqa: E402
from mrengine.spectral import istft, stft  # noqa: E402
from separation_bench import clamp_mix  # noqa: E402

LISTEN = ENGINE / "out" / "listening"
FULLDIR = ENGINE / "out" / "research" / "sepbench2" / "full"
ROUND = "2026-12-07-separation-r2"
CLIPDIR = ROOT / "listening" / "rounds" / ROUND / "clips"
KIM, HQ4 = "vocals_mel_band_roformer.ckpt", "UVR-MDX-NET-Inst_HQ_4.onnx"
FULLM = "mel_band_roformer_instrumental_fullness_v3_gabox.ckpt"

# (번호, 곡, 시작초, 끝초, 비교 후보) — 비교는 언제나 NOW 대 후보 하나
PLAN = [
    ("01", "s02", 38, 54, "FULL"),   # Circle of Life: 챈트 진입 0:43.5~0:45, 드럼 0:48.5~0:52
    ("02", "s01", 140, 155, "FULL"),  # Bohemian Rhapsody 합창
    ("03", "s16", 84, 99, "FULL"),   # Nella fantasia 라이브 합창
    ("04", "s15", None, None, "MIX"),  # Do You Hear the People Sing (합창 큰 곳 자동)
    ("05", "s19", 54, 69, "MIX"),    # 주기도문
    ("06", "s20", None, None, "MIX"),  # 히브리 노예들의 합창 (자동)
    ("07", "s07", 111, 126, "BASS"),  # 에스메랄다 베이스 1:51~2:06
]


def no_checksum_sep(model: str, work: Path):
    from audio_separator.separator import Separator
    from mrengine.separate import MODEL_DIR
    work.mkdir(parents=True, exist_ok=True)
    s = Separator(model_file_dir=str(MODEL_DIR), output_dir=str(work), output_format="WAV",
                  normalization_threshold=1.0, sample_rate=SR, log_level=30)
    s._model_checksums = {}  # 운영 모델 파일을 지우지 않게(12-06 사고)
    s.load_model(model)
    return s


def free():
    gc.collect()
    try:
        import torch
        torch.cuda.empty_cache()
    except Exception:
        pass


def mix_of(sid):
    idx = json.loads((LISTEN / "index.json").read_text(encoding="utf-8"))
    return load_audio(ROOT / idx[sid])


def sep_all_stems(raw, mix, work: Path) -> dict[str, np.ndarray]:
    import re
    import soundfile as sf
    from mrengine.audio_io import fit_length
    inp = work / "input.wav"
    p = max(1.0, float(np.max(np.abs(mix))) / 0.9)
    sf.write(str(inp), (mix / p).T, SR, subtype="FLOAT")
    outs = raw.separate(str(inp))
    inp.unlink(missing_ok=True)
    st = {}
    for o in outs:
        pth = Path(o) if Path(o).is_absolute() else work / o
        m = re.search(r"_\(([^)]+)\)_", pth.name)
        if m:
            x, _ = sf.read(str(pth), dtype="float32", always_2d=True)
            x = x.T * p
            if x.shape[0] != mix.shape[0]:
                x = np.repeat(x[:1], mix.shape[0], 0) if x.shape[0] == 1 else x[: mix.shape[0]]
            st[m.group(1).lower()] = fit_length(x, mix.shape[1]).astype(np.float32)
        pth.unlink(missing_ok=True)
    return st


def stems_path(sid, key):
    return FULLDIR / sid / key.replace(":", "__")


def cached(sid, key):
    d = stems_path(sid, key)
    if (d / "_done").exists():
        return {p.stem: np.load(p) for p in d.glob("*.npy")}
    return None


def save(sid, key, st):
    d = stems_path(sid, key)
    d.mkdir(parents=True, exist_ok=True)
    for k, v in st.items():
        np.save(d / f"{k}.npy", v)
    (d / "_done").write_text("ok")


def sep_cmd(sids):
    work = FULLDIR / "_work"
    jobs = [(FULLM, [s for s in sids if s != "s07"] + ["s07"]), ("htdemucs.yaml", ["s07"])]
    for model, ss in jobs:
        todo = [s for s in ss if cached(s, model) is None]
        if not todo:
            continue
        raw = no_checksum_sep(model, work)
        for s in todo:
            save(s, model, sep_all_stems(raw, mix_of(s), work))
            print("sep", model, s, flush=True)
        del raw
        free()
    if cached("s07", f"{KIM}@htdemucs:other") is None:
        raw = no_checksum_sep(KIM, work)
        other = cached("s07", "htdemucs.yaml")["other"]
        save("s07", f"{KIM}@htdemucs:other", sep_all_stems(raw, other, work))
        print("sep kim on other s07", flush=True)
        del raw
        free()


def model_stems(sid, key):
    if key in (KIM, HQ4):
        d = LISTEN / sid / "stems_cache" / key
        return np.load(d / "instrumental.npy"), np.load(d / "vocals.npy")
    st = cached(sid, key)
    inst = st["instrumental"] if "instrumental" in st else sum(v for k, v in st.items() if k != "vocals")
    return inst, st["vocals"]


def a1(x, mix):
    out = np.zeros_like(x)
    for c in range(mix.shape[0]):
        out[c] = istft(clamp_mix(stft(x[c:c + 1]), stft(mix[c:c + 1])), mix.shape[1])[0]
    return out


def separation_stage(sid, cand, mix):
    n = mix.shape[1]
    ki, kv = model_stems(sid, KIM)
    if cand in ("NOW", "BASS"):
        hi, hv = model_stems(sid, HQ4)
        base, voc = ensemble([ki, hi], n, "avg"), ensemble([kv, hv], n, "avg")
    elif cand == "FULL":
        base, voc = model_stems(sid, FULLM)
    elif cand == "MIX":
        fi, fv = model_stems(sid, FULLM)
        base, voc = ensemble([fi, ki], n, "avg"), ensemble([fv, kv], n, "avg")
    else:
        raise ValueError(cand)
    if cand == "BASS":
        import bassfix as BF
        st = cached(sid, "htdemucs.yaml")
        osep = cached(sid, f"{KIM}@htdemucs:other")["instrumental"] if "instrumental" in cached(sid, f"{KIM}@htdemucs:other") else cached(sid, f"{KIM}@htdemucs:other")["other"]
        b1 = st["drums"] + st["bass"] + osep
        out = np.zeros_like(mix)
        for c in range(mix.shape[0]):
            out[c] = BF.build(mix[c:c + 1], b1[c:c + 1], base[c:c + 1], "dyn", 3.0)[0]
        return out, voc
    return a1(base, mix), voc


def mr_cmd(sids_cands):
    from mrengine.separate import MODEL_DIR, AudioSeparatorBackend
    raw = no_checksum_sep(KIM, FULLDIR / "_work_res")
    kim = AudioSeparatorBackend(KIM, MODEL_DIR, FULLDIR / "_work_res", _sep=raw)
    log = {}
    for sid, cand in sids_cands:
        f = FULLDIR / sid / f"{cand}_final.npy"
        if f.exists():
            continue
        mix = mix_of(sid)
        base, voc = separation_stage(sid, cand, mix)
        secs = detect_vocal_sections(voc, mix)
        rest, _ = restore_choir(mix, base, voc, secs, 1.0)
        rest, gains = restore_section_loudness(rest, mix, secs, 6.0)
        rest, spans = scan_and_reduce(rest, kim, -30.0)
        f.parent.mkdir(parents=True, exist_ok=True)
        np.save(f, rest.astype(np.float32))
        np.save(FULLDIR / sid / f"{cand}_base.npy", base.astype(np.float32))
        log[f"{sid}:{cand}"] = dict(sections=len(secs), choir=sum(s.kind == "choir" for s in secs), residual_spans=len(spans))
        print("mr", sid, cand, log[f"{sid}:{cand}"], flush=True)
        free()
    p = FULLDIR / "mr_log.json"
    old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    p.write_text(json.dumps({**old, **log}, ensure_ascii=False, indent=1), encoding="utf-8")


def auto_window(sid, sec=15.0):
    """보컬/원곡 비가 가장 높은(합창이 큰) 15초."""
    mix = mix_of(sid)
    v = np.load(LISTEN / sid / "stems_cache" / KIM / "vocals.npy")  # Kim 보컬(곡마다 있음)
    st = int(0.5 * SR)
    pm = np.array([np.mean(mix[:, i:i + st] ** 2) for i in range(0, mix.shape[1] - st, st)])
    pv = np.array([np.mean(v[:, i:i + st] ** 2) for i in range(0, mix.shape[1] - st, st)])
    k = int(sec / 0.5)
    loud = pm > pm.max() * 1e-2
    score = np.where(loud, pv / np.maximum(pm, 1e-12), 0) * np.where(loud, pv, 0) ** 0.5
    c = np.concatenate([[0], np.cumsum(score)])
    j = int(np.argmax(c[k:] - c[:-k]))
    return j * 0.5, j * 0.5 + sec


def fade(x, ms=20):
    k = int(SR * ms / 1000)
    r = np.linspace(0, 1, k, dtype=np.float32)
    x = x.copy()
    x[:, :k] *= r
    x[:, -k:] *= r[::-1]
    return x


def clips_cmd():
    CLIPDIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261207)
    key = []
    for no, sid, a, b, cand in PLAN:
        if a is None:
            a, b = auto_window(sid)
        A = np.load(FULLDIR / sid / "NOW_final.npy")
        B = np.load(FULLDIR / sid / f"{cand}_final.npy")
        A, B = finalize_pair(A, B)
        s, e = int(a * SR), int(b * SR)
        x_is_now = rng.random() < 0.5
        X, Y = (A, B) if x_is_now else (B, A)
        write_wav(CLIPDIR / f"{no}_X.wav", fade(X[:, s:e]))
        write_wav(CLIPDIR / f"{no}_Y.wav", fade(Y[:, s:e]))
        key.append(dict(clip=no, song=sid, start_s=a, end_s=b, X="NOW" if x_is_now else cand,
                        Y=cand if x_is_now else "NOW"))
    (ENGINE / "out" / "listening" / f"{ROUND}_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(key, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sep", "mr", "clips"])
    a = ap.parse_args()
    sids = sorted({p[1] for p in PLAN})
    if a.cmd == "sep":
        sep_cmd(sids)
    elif a.cmd == "mr":
        jobs = [(p[1], "NOW") for p in PLAN] + [(p[1], p[4]) for p in PLAN]
        mr_cmd(jobs)
    else:
        clips_cmd()


if __name__ == "__main__":
    main()

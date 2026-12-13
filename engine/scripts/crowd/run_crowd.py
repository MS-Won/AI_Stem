"""박수·환호(관객 소리) 제거 가능성 시험 (대표 지시 2026-12-13).

audio-separator의 관객 소리 모델 2개로 라이브 곡을 나눠 '관객 없음'/'관객' 두 파일을 만들고,
관객 쪽 에너지가 곡의 어디에 몰리는지(박수 구간)를 숫자로 남긴다. 판정은 청취로 한다.

  .venv/Scripts/python scripts/crowd/run_crowd.py run      # 곡 하나씩, 모델 하나씩(RAM 16GB)
  .venv/Scripts/python scripts/crowd/run_crowd.py clips    # 청취용 MP3 구간 만들기
"""
from __future__ import annotations

import gc
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[3]
ENGINE = ROOT / "engine"
OUT = ENGINE / "out" / "research" / "crowd"
MODELS = {
    "mdx": "UVR-MDX-NET_Crowd_HQ_1.onnx",
    "rof": "mel_band_roformer_crowd_aufr33_viperx_sdr_8.7144.ckpt",
}
SONGS = {
    "s1": ROOT / "listening/songs/live/live_Cruel Summer.mp3",
    "s2": ROOT / "listening/songs/live/live_금지된 사랑.mp3",
    "s3": ROOT / "listening/songs/live/live_춤을 춰요 에스메랄다.mp3",
    "s4": ROOT / "Test AR/Do You Hear The People Sing  Royal Variety Performance 2025.mp3",
}
SR = 44100


def to_wav(src: Path, dst: Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-ar", str(SR), "-ac", "2", str(dst)], check=True)


def run() -> None:
    from audio_separator.separator import Separator

    OUT.mkdir(parents=True, exist_ok=True)
    for tag, model in MODELS.items():
        sep = Separator(model_file_dir=str(ENGINE / "models"), output_dir=str(OUT / "tmp"), output_format="WAV",
                        normalization_threshold=1.0, sample_rate=SR)
        sep.load_model(model)
        for sid, src in SONGS.items():
            d = OUT / sid
            d.mkdir(parents=True, exist_ok=True)
            if (d / f"{tag}_nocrowd.wav").exists():
                continue
            inp = d / "in.wav"
            if not inp.exists():
                to_wav(src, inp)
            outs = sep.separate(str(inp))
            for o in outs:
                p = Path(o) if Path(o).is_absolute() else OUT / "tmp" / o
                name = p.name.lower()
                kind = "nocrowd" if ("no crowd" in name or "no_crowd" in name or "(other)" in name) else "crowd"
                shutil.move(str(p), d / f"{tag}_{kind}.wav")
            print(sid, tag, "done", flush=True)
            gc.collect()
        del sep
        gc.collect()
    stats()


def stats() -> None:
    """1초 단위로 관객 쪽 에너지 비율(관객/원곡)을 재서, 관객 소리가 큰 구간을 찾는다."""
    res = {}
    for sid in SONGS:
        d = OUT / sid
        mix, _ = sf.read(d / "in.wav", dtype="float32")
        res[sid] = {}
        for tag in MODELS:
            f = d / f"{tag}_crowd.wav"
            if not f.exists():
                continue
            cr, _ = sf.read(f, dtype="float32")
            n = min(len(mix), len(cr)) // SR
            e = lambda x: np.array([np.mean(x[i * SR:(i + 1) * SR] ** 2) + 1e-12 for i in range(n)])
            ratio_db = 10 * np.log10(e(cr[: n * SR]) / e(mix[: n * SR]))
            top = np.argsort(ratio_db)[::-1][:5]
            res[sid][tag] = {
                "crowd_share_db_median": round(float(np.median(ratio_db)), 1),
                "loudest_crowd_sec": sorted(int(t) for t in top),
                "loudest_crowd_db": [round(float(ratio_db[t]), 1) for t in sorted(top)],
            }
    (OUT / "stats.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


def clips(spec: dict[str, list[int]]) -> None:
    """곡마다 고른 시작 초에서 12초씩: 원곡 / 관객 없음(mdx, rof) / 관객만(rof)."""
    cd = OUT / "clips"
    cd.mkdir(exist_ok=True)
    for sid, starts in spec.items():
        d = OUT / sid
        for k, st in enumerate(starts):
            for name, f in [("1orig", "in.wav"), ("2nocrowd_mdx", "mdx_nocrowd.wav"),
                            ("3nocrowd_rof", "rof_nocrowd.wav"), ("4crowd_only_rof", "rof_crowd.wav")]:
                if not (d / f).exists():
                    continue
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(st), "-t", "12", "-i", str(d / f),
                                "-af", "afade=t=in:d=0.3,afade=t=out:st=11.7:d=0.3", "-b:a", "192k",
                                str(cd / f"{sid}_{k}_{name}.mp3")], check=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        run()
    elif cmd == "stats":
        stats()
    elif cmd == "clips":
        clips(json.loads(sys.argv[2]))

"""청취용: 곡마다 음량 맞춤이 가장 크게 걸린 합창 구간 20초 → 1 정답MR / 2 지금운영 / 3 상한1.5dB (같은 배율, MP3)."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "src"))
from bench import OUT, TEST
from mrengine.audio_io import load_audio, write_wav
SEND = OUT / "send"; SEND.mkdir(parents=True, exist_ok=True)
meta = json.loads((TEST / "meta.json").read_text(encoding="utf-8"))
for sid, m in meta.items():
    rep = json.loads((OUT / "runs" / "NOW" / sid / "report.json").read_text(encoding="utf-8"))
    i = int(np.argmax(rep["section_gains_db"])); s = rep["sections"][i]
    mid = (s["start_s"] + s["end_s"]) / 2; t0 = max(0.0, mid - 10)
    a, b = int(t0 * 44100), int((t0 + 20) * 44100)
    k = np.float32(10 ** (rep["final_gain_db"] / 20))
    srcs = {"1_정답MR": load_audio(str(TEST / sid / "mr_true.wav")) * k,
            "2_지금운영": load_audio(str(OUT / "runs" / "NOW" / sid / "mr_restored.wav")),
            "3_새상한1.5": load_audio(str(OUT / "runs" / "G1.5" / sid / "mr_restored.wav"))}
    mm, ss = divmod(int(t0), 60)
    for name, x in srcs.items():
        w = OUT / "tmp_clip.wav"; write_wav(w, x[:, a:b])
        dst = SEND / f"{m['name'].replace(' ', '')}_{mm}{ss:02d}_{name}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(w), "-b:a", "192k", str(dst)], check=True)
    print(m["name"], f"{mm}:{ss:02d}", "gain", round(rep["section_gains_db"][i], 1))

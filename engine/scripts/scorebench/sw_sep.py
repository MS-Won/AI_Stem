"""연구 비교용: BS-Roformer-SW(운영 금지, 라이선스 불명)로 입력을 나눠 피아노 등 stem을 저장. 사용: python sw_sep.py <입력>... (각 입력 옆에 sw_<stem>.wav)
사용: engine/.venv/Scripts/python scripts/scorebench/sw_sep.py <입력>...
"""
import re, sys, shutil
from pathlib import Path
import numpy as np, soundfile as sf
from audio_separator.separator import Separator
ENGINE = Path("D:/00 My Project/06 Stem/engine")
work = ENGINE / "out" / "research" / "_sw_work"; work.mkdir(exist_ok=True)
sep = Separator(model_file_dir=str(ENGINE / "models"), output_dir=str(work), output_format="WAV",
                normalization_threshold=1.0, sample_rate=44100, log_level=30)
sep._model_checksums = {}  # 운영 모델 파일을 지우지 않게(sepbench2.no_checksum과 같음)
sep.load_model("BS-Roformer-SW.ckpt")
rx = re.compile(r"_\(([^)]+)\)_")
for a in sys.argv[1:]:
    src = Path(a)
    if (src.parent / "sw_piano.wav").exists():
        continue
    inp = work / "input.wav"
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ar", "44100", "-ac", "2", str(inp)], check=True)
    for o in sep.separate(str(inp)):
        p = Path(o) if Path(o).is_absolute() else work / o
        m = rx.search(p.name)
        if m:
            shutil.move(str(p), str(src.parent / f"sw_{m.group(1).lower()}.wav"))
        else:
            p.unlink(missing_ok=True)
    print("done", src, flush=True)

"""합창 구간 음량 맞춤(restore_section_loudness) 상한을 바꿔 시험지 점수 보기. 분리(mr_baseline)·구간은 NOW 실행 결과 재사용.
(복구 restore_choir는 이 5곡에서 양이 거의 0 → 생략해도 같음)"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "src"))
from bench import OUT, TEST, score
from mrengine.audio_io import load_audio, write_wav
from mrengine.loudness import restore_section_loudness
from mrengine.sections import Section
for g in [float(a) for a in sys.argv[1:]]:
    tag = f"G{g:g}"
    for d in sorted(p for p in TEST.iterdir() if p.is_dir()):
        src = OUT / "runs" / "NOW" / d.name
        rep = json.loads((src / "report.json").read_text(encoding="utf-8"))
        secs = [Section(s["start_s"], s["end_s"], s["kind"]) for s in rep["sections"]]
        mix = load_audio(str(d / "mix.wav")) * np.float32(10 ** (rep["final_gain_db"] / 20))
        base = load_audio(str(src / "mr_baseline.wav"))
        out, _ = restore_section_loudness(base, mix, secs, g) if g > 0 else (base, None)
        (OUT / "runs" / tag / d.name).mkdir(parents=True, exist_ok=True)
        write_wav(OUT / "runs" / tag / d.name / "mr_restored.wav", out)
    score(tag)

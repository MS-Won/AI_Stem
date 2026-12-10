"""육성(mr 제거) 파일 안에 MR이 얼마나 섞여 있나: voice를 정렬한 mr에 투영."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import songs, db, load_audio
from align import lag_of, shift
for name, fs in songs():
    x = {k: load_audio(str(p)) for k, p in fs.items()}
    n = x["voice"].shape[1]
    L, cc = lag_of(x["voice"].mean(0), x["mr"].mean(0), 10 * 44100)
    mr = shift(x["mr"], L, n)
    g = float(np.sum(x["voice"] * mr) / (np.sum(mr * mr) + 1e-9))
    same = db(x["mix"][:, :n] - x["voice"]) - db(x["mix"][:, :n])
    print(f"{name}: voice 안 mr 상관 {cc:.2f} 지연 {L/44100:+.3f}s, mr 몫 {db(g*mr)-db(x['voice']):.1f}dB | mix-voice {same:.1f}dB")

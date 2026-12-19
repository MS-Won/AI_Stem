"""실제 곡: '분리 피아노 + 그 밖' 근사 = 반주(MR) − 드럼 − 베이스, 90초 창. stem 합 = MR(합 보정)이라는 전제를 확인하며 만든다.
사용: engine/.venv/Scripts/python scripts/scorebench/make_po.py <곡 폴더>... (window.txt, mr_restored·drums·bass·piano.mp3 필요)
"""
import subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
def dec(p, st, dur=90):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(st), "-t", str(dur), "-i", str(p), "-f", "f32le", "-ac", "2", "-ar", "44100", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2).T
for s in sys.argv[1:]:
    d = Path(s); st = float((d / "window.txt").read_text().split("start=")[1])
    mr, dr, ba, pi = (dec(d / f, st) for f in ("mr_restored.mp3", "drums.mp3", "bass.mp3", "piano.mp3"))
    n = min(x.shape[1] for x in (mr, dr, ba, pi)); mr, dr, ba, pi = (x[:, :n] for x in (mr, dr, ba, pi))
    po = mr - dr - ba
    oth = po - pi
    rms = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    print(d.name, f"MR {rms(mr):.1f} drums {rms(dr):.1f} bass {rms(ba):.1f} piano {rms(pi):.1f} other(est) {rms(oth):.1f} po {rms(po):.1f} dB")
    sf.write(str(d / "po_win.wav"), po.T, 44100, subtype="FLOAT")

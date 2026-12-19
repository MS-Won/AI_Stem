"""박·마디 찾기 비교: librosa(지금) vs Beat This!(MIT). 시험지 1판 piano.wav, 정답 POP909 beat_midi.txt.
사용: venv_amt/Scripts/python -I scripts/scorebench/beat_eval.py <시험지 1판 폴더> <POP909 폴더>
(venv_amt의 torchaudio는 연구용 대체 모듈: transforms.MelSpectrogram을 12-20에 더함)
"""
import json, sys
from pathlib import Path
import numpy as np, librosa, mir_eval
from beat_this.inference import File2Beats
exam, pop = Path(sys.argv[1]), Path(sys.argv[2])
LEAD = 1.0
bt = File2Beats(checkpoint_path="final0", device="cuda", dbn=False)
def lib(p):
    y, sr = librosa.load(str(p), sr=22050, mono=True)
    _, b = librosa.beat.beat_track(y=y, sr=sr, units="time", tightness=100); b = np.asarray(b, float)
    if 60 / np.median(np.diff(b)) > 135:
        env = librosa.onset.onset_strength(y=y, sr=sr); fr = np.clip(librosa.time_to_frames(b, sr=sr), 0, len(env) - 1)
        b = b[int(np.argmax([env[fr[0::2]].mean(), env[fr[1::2]].mean()]))::2]
    return b
rows = []
for d in sorted(p for p in exam.iterdir() if (p / "meta.json").exists()):
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    t = np.loadtxt(pop / m["pop909"].zfill(3) / "beat_midi.txt"); tt = t[:, 0] - m["window_start"] + LEAD
    dur = librosa.get_duration(path=str(d / "piano.wav")); k = (tt > 0) & (tt < dur)
    ref, refd = tt[k], tt[k & (t[:, 2] > 0)]
    lb = lib(d / "piano.wav"); bb, bd = bt(str(d / "piano.wav"))
    tb = 60 / np.median(np.diff(ref))
    r = {"item": d.name, "true_bpm": round(tb, 1),
         "lib_bpm": round(60 / np.median(np.diff(lb)), 1), "bt_bpm": round(60 / np.median(np.diff(bb)), 1),
         "lib_F": round(mir_eval.beat.f_measure(ref, lb), 3), "bt_F": round(mir_eval.beat.f_measure(ref, bb), 3),
         "bt_down_F": round(mir_eval.beat.f_measure(refd, bd), 3) if len(bd) else 0.0}
    rows.append(r); print(r, flush=True)
ok = lambda k: sum(abs(r[k] - r["true_bpm"]) / r["true_bpm"] < 0.04 for r in rows)
print("빠르기 맞음 librosa %d/%d, BeatThis %d/%d" % (ok("lib_bpm"), len(rows), ok("bt_bpm"), len(rows)))
print("박 F 평균 librosa %.3f, BeatThis %.3f, 마디 첫박 F(BeatThis) %.3f" % tuple(np.mean([[r["lib_F"], r["bt_F"], r["bt_down_F"]] for r in rows], 0)))

"""Score 피아노 시험지 만들기 (2026-12-19 연구, docs/company/research/2026-12-19-piano-transcription.md).

정답을 아는 피아노(POP909 팝 피아노 반주 MIDI, MIT) → FluidSynth + MS Basic 피아노(MIT)로 소리 →
실제 곡에서 분리한 드럼·베이스·보컬과 섞어 '가짜 곡'을 만든다. 문항마다:
  mix.wav(분리 단계 입력), piano.wav(깨끗한 피아노), truth.mid(정답 음), meta.json

사용: venv_bp/Scripts/python scripts/scorebench/build_exam.py <POP909 폴더> <반주 폴더들(쉼표)> <출력 폴더> [문항 수] [--bleed]
반주 폴더에는 drums.mp3, bass.mp3, vocals.mp3가 있어야 한다(Sound 결과).

--bleed (시험지 2판, 12-19 대표 연구 과제 "다른 악기 음 가려내기"): 정답 피아노는 PIANO 트랙만.
MELODY·BRIDGE 트랙은 피아노가 아닌 악기(현악·합창·바이올린·플루트·기타·신스 등)로 소리 내 섞는다 →
분리된 피아노 트랙에 다른 악기 음이 새어 드는 상황. 어떤 악기로 냈는지는 bleed.mid(악기 이름 'MELODY:40' 꼴)에 남긴다.
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import pretty_midi
import soundfile as sf

SR = 44100
LEAD = 1.0  # 앞 여백(초)
LENGTH = 40.0  # 피아노 구간 길이(초)
TOTAL = LEAD + LENGTH + 1.0
OUT_ROOT = Path(__file__).resolve().parents[2] / "out" / "research" / "score_piano"
FLUIDSYNTH = OUT_ROOT / "dl_fluidsynth" / "fluidsynth-v2.6.4-win10-x64-cpp11" / "bin" / "fluidsynth.exe"
SOUNDFONT = Path(r"C:\Program Files\MuseScore 4\sound\MS Basic.sf3")


# 새어 드는 악기(GM 프로그램 번호, 0부터): 멜로디는 노래처럼 한 음씩, 브리지는 반주 성부
BLEED_MELODY = (40, 52, 73, 65, 81, 56, 53)  # 바이올린, 합창 '아', 플루트, 알토 색소폰, 신스 리드, 트럼펫, 합창 '우'
BLEED_BRIDGE = (48, 27, 89, 24, 61, 52)  # 현악 합주, 일렉 기타, 신스 패드, 나일론 기타, 금관 합주, 합창


def piano_notes(mid: Path, w0: float, tracks=("PIANO", "BRIDGE")) -> list[pretty_midi.Note]:
    """tracks(기본: PIANO·BRIDGE, 둘 다 피아노로 연주)에서 [w0, w0+LENGTH) 안에 시작하는 음을 꺼내 LEAD초 뒤로 옮긴다."""
    m = pretty_midi.PrettyMIDI(str(mid))
    out = []
    for inst in m.instruments:
        if inst.name.upper() not in tracks:
            continue
        for n in inst.notes:
            if w0 <= n.start < w0 + LENGTH:
                end = min(n.end, w0 + LENGTH)
                out.append(pretty_midi.Note(n.velocity, n.pitch, n.start - w0 + LEAD, end - w0 + LEAD))
    return sorted(out, key=lambda n: (n.start, n.pitch))


def render(notes, dst_mid: Path, dst_wav: Path, program: int = 0, name: str = "Piano") -> np.ndarray:
    pm = pretty_midi.PrettyMIDI()
    inst = pretty_midi.Instrument(program=program, name=name)
    inst.notes = notes
    pm.instruments.append(inst)
    pm.write(str(dst_mid))
    subprocess.run([str(FLUIDSYNTH), "-ni", "-q", "-C", "0", "-g", "0.6", "-r", str(SR), "-F", str(dst_wav),
                    str(SOUNDFONT), str(dst_mid)], check=True)
    y, _ = sf.read(str(dst_wav), dtype="float32", always_2d=True)
    return fit(y.T)


def fit(x: np.ndarray) -> np.ndarray:
    n = int(TOTAL * SR)
    x = x[:, :n]
    return np.pad(x, ((0, 0), (0, n - x.shape[1]))) if x.shape[1] < n else x


def load_acc(folder: Path, offset: float) -> np.ndarray:
    parts = []
    for name in ("drums.mp3", "bass.mp3", "vocals.mp3"):
        y, _ = librosa.load(str(folder / name), sr=SR, mono=False, offset=offset, duration=TOTAL)
        parts.append(fit(np.atleast_2d(y)))
    return np.sum(parts, axis=0).astype(np.float32)


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9)


def main() -> int:
    pop = Path(sys.argv[1])
    accs = [Path(p) for p in sys.argv[2].split(",")]
    out = Path(sys.argv[3])
    bleed = "--bleed" in sys.argv
    args = [a for a in sys.argv if a != "--bleed"]
    count = int(args[4]) if len(args) > 4 else 12
    rng = random.Random(20 if bleed else 19)
    (out / "_upload").mkdir(parents=True, exist_ok=True)
    songs = sorted(d for d in pop.iterdir() if d.is_dir() and (d / f"{d.name}.mid").exists())
    picked = rng.sample(songs, count)
    for i, song in enumerate(picked):
        d = out / f"{i:02d}"
        d.mkdir(parents=True, exist_ok=True)
        m = pretty_midi.PrettyMIDI(str(song / f"{song.name}.mid"))
        first = min(n.start for inst in m.instruments if inst.name.upper() == "PIANO" for n in inst.notes)
        w0 = first + 15.0
        notes = piano_notes(song / f"{song.name}.mid", w0, ("PIANO",) if bleed else ("PIANO", "BRIDGE"))
        piano = render(notes, d / "truth.mid", d / "piano_raw.wav")
        (d / "piano_raw.wav").unlink()
        others, meta_bleed = [], {}
        if bleed:
            bm = pretty_midi.PrettyMIDI()
            for track, progs, lo, hi in (("MELODY", BLEED_MELODY, -3.0, 3.0), ("BRIDGE", BLEED_BRIDGE, -6.0, 0.0)):
                tn = piano_notes(song / f"{song.name}.mid", w0, (track,))
                if not tn:
                    continue
                prog = rng.choice(progs)
                y = render(tn, d / "bleed_raw.mid", d / "bleed_raw.wav", prog, f"{track}:{prog}")
                (d / "bleed_raw.mid").unlink()
                (d / "bleed_raw.wav").unlink()
                db = rng.uniform(lo, hi)
                others.append(y * (rms(piano) / rms(y)) * 10 ** (db / 20))
                inst = pretty_midi.Instrument(program=prog, name=f"{track}:{prog}")
                inst.notes = tn
                bm.instruments.append(inst)
                meta_bleed[track] = {"program": prog, "vs_piano_db": round(db, 2), "notes": len(tn)}
            bm.write(str(d / "bleed.mid"))
        acc_dir = accs[i % len(accs)]
        dur = librosa.get_duration(path=str(acc_dir / "drums.mp3"))
        offset = rng.uniform(20.0, max(21.0, dur - TOTAL - 20.0))
        acc = load_acc(acc_dir, offset)
        gain_db = rng.uniform(-6.0, 0.0)
        g = rms(acc) / rms(piano) * 10 ** (gain_db / 20)
        piano = piano * g
        others = [o * g for o in others]
        mix = acc + piano + (np.sum(others, axis=0) if others else 0.0)
        peak = float(np.max(np.abs(mix)))
        s = min(1.0, 0.89 / peak)  # -1 dBFS
        sf.write(str(d / "mix.wav"), (mix * s).T, SR, subtype="PCM_16")
        sf.write(str(d / "piano.wav"), (piano * s).T, SR, subtype="PCM_16")
        sf.write(str(out / "_upload" / f"scorebench_{i:02d}.wav"), (mix * s).T, SR, subtype="PCM_16")
        meta = {"pop909": song.name, "window_start": round(w0, 2), "notes": len(notes), "acc": acc_dir.name,
                "acc_offset": round(offset, 2), "piano_vs_acc_db": round(gain_db, 2), "bleed": meta_bleed}
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        print(i, meta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

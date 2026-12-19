"""시험지 문항의 피아노 소리를 채보 모델로 MIDI로 옮긴다. 결과: <문항>/est/<단계>__<모델>.mid

단계: clean = piano.wav(깨끗한 피아노), sep = sep_piano.mp3(실제 Sound 분리 결과),
     mix = 원곡, po = 분리 피아노+그 밖, nov = 분리 피아노+그 밖+베이스(보컬·드럼 뺀 반주)
모델: bp(Basic Pitch, venv_bp), transkun·kong(venv_amt). 모델마다 맞는 가상환경으로 실행한다.

사용: <venv>/Scripts/python scripts/scorebench/transcribe.py <시험지 폴더> <모델> [단계,단계]
     또는 곡 폴더 하나: ... --files <입력 오디오> <출력 MIDI> <모델>
"""
from __future__ import annotations

import sys
from pathlib import Path

STAGES = {"clean": "piano.wav", "sep": "sep_piano.mp3",
          # 12-20: 분리 피아노 대신 다른 입력으로 채보(피아노 전용 모델이 다른 악기를 무시하는지)
          "mix": "mix.wav", "po": "sep_po.wav", "nov": "sep_nov.wav",
          # 비교 기준(운영 금지·라이선스 불명): BS-Roformer-SW 피아노 / 피아노+그 밖
          "sw": "sw_piano.wav", "swpo": "sw_po.wav"}


def make_bp():
    from basic_pitch import ICASSP_2022_MODEL_PATH
    from basic_pitch.inference import Model, predict

    model = Model(ICASSP_2022_MODEL_PATH)

    def run(src: Path, dst: Path) -> None:
        _, midi, _ = predict(str(src), model, onset_threshold=0.5, frame_threshold=0.3, minimum_note_length=58,
                             minimum_frequency=27.5, maximum_frequency=4200, melodia_trick=True)
        midi.write(str(dst))

    return run


def make_transkun(device: str = "cuda"):
    import moduleconf
    import numpy as np
    import pkg_resources
    import soxr
    import torch
    from transkun.Data import writeMidi
    from transkun.transcribe import readAudio

    conf = moduleconf.parseFromFile(pkg_resources.resource_filename("transkun", "pretrained/2.0.conf"))
    model = conf["Model"].module.TransKun(conf=conf["Model"].config).to(device)
    ck = torch.load(pkg_resources.resource_filename("transkun", "pretrained/2.0.pt"), map_location=device)
    model.load_state_dict(ck.get("best_state_dict", ck.get("state_dict")), strict=False)
    model.eval()
    torch.set_grad_enabled(False)

    def run(src: Path, dst: Path) -> None:
        fs, audio = readAudio(str(src))
        if fs != model.fs:
            audio = soxr.resample(audio, fs, model.fs)
        notes = model.transcribe(torch.from_numpy(np.ascontiguousarray(audio)).to(device), discardSecondHalf=False)
        writeMidi(notes).write(str(dst))

    return run


def make_kong(device: str = "cuda"):
    import librosa
    import torch
    from piano_transcription_inference import PianoTranscription, sample_rate

    tr = PianoTranscription(device=torch.device(device), checkpoint_path=None)

    def run(src: Path, dst: Path) -> None:
        # 패키지의 load_audio는 옛 librosa API를 써서 지금 librosa에서 깨진다 → 직접 읽는다
        audio, _ = librosa.load(str(src), sr=sample_rate, mono=True)
        tr.transcribe(audio, str(dst))

    return run


MAKERS = {"bp": make_bp, "transkun": make_transkun, "kong": make_kong}


def main() -> int:
    if sys.argv[1] == "--files":
        src, dst, name = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
        dst.parent.mkdir(parents=True, exist_ok=True)
        MAKERS[name]()(src, dst)
        return 0
    exam, name = Path(sys.argv[1]), sys.argv[2]
    stages = sys.argv[3].split(",") if len(sys.argv) > 3 else list(STAGES)
    run = MAKERS[name]()
    for d in sorted(p for p in exam.iterdir() if p.is_dir() and (p / "truth.mid").exists()):
        for st in stages:
            src = d / STAGES[st]
            dst = d / "est" / f"{st}__{name}.mid"
            if not src.exists() or dst.exists():
                continue
            dst.parent.mkdir(exist_ok=True)
            run(src, dst)
            print(d.name, st, name, "완료", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

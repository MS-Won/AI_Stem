import shutil
import subprocess

import numpy as np
import pytest
import soundfile as sf

from mrengine.keyshift import ffmpeg_args, key_file_name, shift_key, validate_semitones


@pytest.mark.parametrize("n", [-6, -1, 1, 6])
def test_validate_accepts_range(n):
    assert validate_semitones(n) == n


@pytest.mark.parametrize("n", [0, -7, 7, 1.5, "2", None, True])
def test_validate_rejects(n):
    with pytest.raises(ValueError):
        validate_semitones(n)


def test_key_file_name_ascii_without_plus():
    assert key_file_name(2) == "mr_key_p2.mp3"
    assert key_file_name(-6) == "mr_key_m6.mp3"


def test_ffmpeg_args_pitch_and_limits(tmp_path):
    args = ffmpeg_args(tmp_path / "src.wav", tmp_path / "out.mp3", -2)
    af = args[args.index("-af") + 1]
    assert f"rubberband=pitch={2 ** (-2 / 12):.6f}" in af
    assert "alimiter=limit=0.89" in af
    assert args[args.index("-b:a") + 1] == "320k"
    assert args[args.index("-ar") + 1] == "44100"
    assert args[-1] == str(tmp_path / "out.mp3")


def test_shift_key_rejects_bad_value_before_running(tmp_path):
    called = []
    with pytest.raises(ValueError):
        shift_key(tmp_path / "a.wav", tmp_path / "b.mp3", 9, run=lambda *a, **k: called.append(1))
    assert not called


def _has_rubberband() -> bool:
    if not shutil.which("ffmpeg"):
        return False
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return " rubberband " in out


def _peak_freq(x: np.ndarray, sr: int) -> float:
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    return float(np.fft.rfftfreq(len(x), 1 / sr)[np.argmax(spec)])


@pytest.mark.skipif(not _has_rubberband(), reason="ffmpeg rubberband 필터 없음")
def test_shift_key_real_ffmpeg_moves_pitch_keeps_length(tmp_path):
    sr = 44100
    t = np.arange(2 * sr) / sr
    fade = np.minimum(1, np.minimum(t, t[::-1]) / 0.05)  # 실제 곡처럼 끝이 뚝 끊기지 않게
    tone = (0.99 * fade * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    src = tmp_path / "src.wav"
    sf.write(src, np.stack([tone, tone], axis=1), sr, subtype="PCM_16")
    dst = tmp_path / "out.mp3"
    shift_key(src, dst, -2)
    y, sr2 = sf.read(dst, dtype="float32", always_2d=True)
    assert sr2 == sr
    assert abs(len(y) - len(tone)) < 0.05 * sr  # 템포 유지(MP3 앞뒤 여백 정도만 차이)
    mid = y[sr // 2 : sr // 2 + sr, 0]
    assert abs(_peak_freq(mid, sr) - 440 * 2 ** (-2 / 12)) < 3  # 약 392Hz
    assert np.max(np.abs(y)) <= 10 ** (-1 / 20) + 0.02  # MP3 디코딩 오차 여유

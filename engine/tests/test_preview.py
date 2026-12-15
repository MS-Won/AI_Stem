"""조정 화면 미리듣기: 저음질 모노 64kbps(대표 결정 12-16, 워터마크 대신)."""
import json
import shutil
import subprocess

import numpy as np
import pytest

from mrengine.audio_io import SR, write_wav
from mrengine.preview import PREVIEW_KBPS, make_preview, preview_name

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffprobe"), reason="ffmpeg 없음")


def test_preview_name():
    assert preview_name("mr_restored.mp3") == "mr_preview.mp3"
    assert preview_name("vocals.mp3") == "vocals_preview.mp3"
    assert preview_name("mr_key_m2.mp3") == "mr_key_m2_preview.mp3"


@needs_ffmpeg
def test_make_preview_is_mono_64k(tmp_path):
    t = np.arange(SR * 3) / SR
    x = np.stack([np.sin(2 * np.pi * 440 * t), np.sin(2 * np.pi * 660 * t)]).astype(np.float32) * 0.3
    write_wav(tmp_path / "a.wav", x)
    make_preview(tmp_path / "a.wav", tmp_path / "p.mp3")
    info = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(tmp_path / "p.mp3")],
        capture_output=True, text=True, check=True).stdout)["streams"][0]
    assert info["channels"] == 1
    assert int(info["bit_rate"]) == PREVIEW_KBPS * 1000

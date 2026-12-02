"""오디오 입출력. 배열 형식은 항상 float32 (channels, samples), 44100Hz."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

SR: int = 44100
_SF_EXTS = {".wav", ".flac"}


class AudioDecodeError(RuntimeError):
    """ffprobe/ffmpeg가 파일을 오디오로 읽지 못했다. 메시지에 도구의 stderr 끝부분을 담는다."""


def _run(cmd: list[str]) -> bytes:
    try:
        return subprocess.run(cmd, capture_output=True, check=True).stdout
    except subprocess.CalledProcessError as e:
        err = (e.stderr or b"").decode(errors="replace").strip()
        raise AudioDecodeError(err[-500:] or f"{cmd[0]} 실패 (코드 {e.returncode})") from e


# 사용자가 올린 파일만 연다. 다른 파일·URL을 끌어오는 컨테이너(재생목록, concat 등)는 거절한다.
_PROTOCOLS = ["-protocol_whitelist", "file,pipe"]
_ALLOWED_FORMATS = {"mp3", "wav", "flac", "mov,mp4,m4a,3gp,3g2,mj2"}


def _channels(path: Path) -> int:
    out = _run(
        ["ffprobe", "-v", "error", *_PROTOCOLS, "-select_streams", "a:0", "-show_entries",
         "stream=channels:format=format_name", "-of", "default=nw=1", str(path)]
    ).decode()
    info = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
    fmt = info.get("format_name", "").strip()
    if fmt not in _ALLOWED_FORMATS:
        raise AudioDecodeError(f"허용하지 않는 형식: {fmt or '알 수 없음'}")
    if not info.get("channels", "").strip():
        raise AudioDecodeError(f"오디오 스트림이 없다: {path.name}")
    return int(info["channels"])


def _resample(x: np.ndarray, sr: int) -> np.ndarray:
    from scipy.signal import resample_poly
    from math import gcd

    g = gcd(SR, sr)
    return resample_poly(x, SR // g, sr // g, axis=1).astype(np.float32)


def load_audio(path: str | Path) -> np.ndarray:
    """(channels, samples) float32, 44100Hz. 채널 수는 원본을 보존한다."""
    path = Path(path)
    if path.suffix.lower() in _SF_EXTS:
        data, sr = sf.read(path, dtype="float32", always_2d=True)
        x = np.ascontiguousarray(data.T)
        return x if sr == SR else _resample(x, sr)
    ch = _channels(path)
    raw = _run(
        ["ffmpeg", "-v", "error", *_PROTOCOLS, "-i", str(path), "-f", "f32le",
         "-ac", str(ch), "-ar", str(SR), "-"]
    )
    return np.frombuffer(raw, dtype="<f4").reshape(-1, ch).T.copy()


def fit_length(audio: np.ndarray, n_samples: int) -> np.ndarray:
    """n_samples에 맞게 자르거나 끝에 0을 채운다."""
    n = audio.shape[1]
    if n >= n_samples:
        return audio[:, :n_samples]
    return np.pad(audio, ((0, 0), (0, n_samples - n)))


def write_wav(path: str | Path, audio: np.ndarray) -> None:
    """16-bit PCM WAV."""
    sf.write(str(path), audio.T, SR, subtype="PCM_16")


def write_mp3(path: str | Path, audio: np.ndarray) -> None:
    """ffmpeg로 320kbps MP3 (임시 WAV 경유)."""
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / "in.wav"
        write_wav(tmp, audio)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-b:a", "320k", str(path)],
            capture_output=True, check=True,
        )

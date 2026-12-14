"""MR 키 조절: ffmpeg rubberband로 템포는 그대로 두고 반음만 옮긴 MP3를 만든다.

대표 승인 2026-12-08. Beta 동안 무료·무제한, 결제 도입 시 유료 기능 후보.
rubberband는 GPL 라이브러리다. 서버(워커) 안에서만 실행하고 배포하지 않는다
(계획서 docs/superpowers/plans/2026-12-08-mr-key-change.md).
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable

KEY_MIN = -6
KEY_MAX = 6
PEAK_LIMIT = 0.89  # 약 -1 dBFS (10 ** (-1/20) ≈ 0.891)
FFMPEG_TIMEOUT_S = 600


def validate_semitones(n: object) -> int:
    """정수 −6..+6, 0 제외(원키는 이미 있는 MR)."""
    if isinstance(n, bool) or not isinstance(n, int) or not KEY_MIN <= n <= KEY_MAX or n == 0:
        raise ValueError(f"반음 값이 잘못됨: {n!r}")
    return n


def key_file_name(n: int) -> str:
    """저장소 파일 이름. '+'는 URL에서 공백으로 바뀔 수 있어 p/m으로 쓴다."""
    n = validate_semitones(n)
    return f"mr_key_{'p' if n > 0 else 'm'}{abs(n)}.mp3"


def ffmpeg_args(src: Path, dst: Path, n: int) -> list[str]:
    ratio = 2 ** (validate_semitones(n) / 12)
    return [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(src),
        "-af", f"rubberband=pitch={ratio:.6f}:pitchq=quality,alimiter=limit={PEAK_LIMIT}:level=disabled",
        "-ar", "44100",
        "-b:a", "320k",
        str(dst),
    ]


def shift_key(src: Path, dst: Path, n: int, run: Callable = subprocess.run) -> None:
    """src(ASCII 경로)를 n 반음 옮겨 dst MP3로 쓴다. 실패하면 예외."""
    args = ffmpeg_args(Path(src), Path(dst), n)
    run(args, check=True, capture_output=True, timeout=FFMPEG_TIMEOUT_S)


TEMPO_MIN = -10
TEMPO_MAX = 10


def transform_args(src: Path, dst: Path, n: int, tempo_pct: int) -> list[str]:
    """키(반음)와 빠르기(%)를 함께 바꾼다. 둘 다 0이면 ValueError. dst 확장자가 .wav면 WAV로 쓴다."""
    if isinstance(n, bool) or not isinstance(n, int) or not KEY_MIN <= n <= KEY_MAX:
        raise ValueError(f"반음 값이 잘못됨: {n!r}")
    if isinstance(tempo_pct, bool) or not isinstance(tempo_pct, int) or not TEMPO_MIN <= tempo_pct <= TEMPO_MAX:
        raise ValueError(f"빠르기 값이 잘못됨: {tempo_pct!r}")
    if n == 0 and tempo_pct == 0:
        raise ValueError("바꿀 것이 없음")
    pitch = 2 ** (n / 12)
    tempo = 1 + tempo_pct / 100
    args = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(src),
        "-af", f"rubberband=tempo={tempo:.6f}:pitch={pitch:.6f}:pitchq=quality,"
               f"alimiter=limit={PEAK_LIMIT}:level=disabled",
        "-ar", "44100",
    ]
    if Path(dst).suffix.lower() != ".wav":
        args += ["-b:a", "320k"]
    return args + [str(dst)]


def transform(src: Path, dst: Path, n: int, tempo_pct: int = 0, run: Callable = subprocess.run) -> None:
    """키·빠르기 변환. 렌더 쪽 기본 변환 함수."""
    run(transform_args(Path(src), Path(dst), n, tempo_pct), check=True, capture_output=True, timeout=FFMPEG_TIMEOUT_S)

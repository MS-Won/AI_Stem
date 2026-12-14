import shutil
from pathlib import Path

import numpy as np
import pytest

from mrengine.audio_io import SR, load_audio, write_wav
from mrengine.wedding import (
    Edit,
    apply_edit,
    guide_mix,
    loudness_gain,
    measure_lufs,
    output_names,
    render_package,
    spare_key,
    validate_edit,
)

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg 없음")


def tone(sec: float, amp: float = 0.3, f: float = 440.0, ch: int = 2) -> np.ndarray:
    t = np.arange(int(sec * SR)) / SR
    x = (amp * np.sin(2 * np.pi * f * t)).astype(np.float32)
    return np.tile(x, (ch, 1))


# --- 편집 목록 ---

def test_default_edit_keeps_everything():
    x = tone(3)
    y = apply_edit(x, Edit(), duration_s=3)
    assert y.shape == x.shape
    np.testing.assert_allclose(y, x, atol=1e-6)


def test_validate_edit_rejects_bad_ranges():
    with pytest.raises(ValueError):
        validate_edit(Edit(keep=[(2.0, 1.0)]), duration_s=10)
    with pytest.raises(ValueError):
        validate_edit(Edit(keep=[(0.0, 5.0), (4.0, 8.0)]), duration_s=10)  # 겹침
    with pytest.raises(ValueError):
        validate_edit(Edit(keep=[(0.0, 11.0)]), duration_s=10)  # 곡 밖
    with pytest.raises(ValueError):
        validate_edit(Edit(fade_out_s=4.0), duration_s=10)  # 끝 페이드는 0/3/5/8


def test_apply_edit_joins_segments_with_crossfade_length():
    x = tone(10)
    e = Edit(keep=[(0.0, 4.0), (6.0, 10.0)], xfade_s=0.06)
    y = apply_edit(x, e, duration_s=10)
    expected = int(4 * SR) + int(4 * SR) - int(0.06 * SR)
    assert y.shape == (2, expected)


def test_apply_edit_fade_out_reaches_silence():
    x = tone(10)
    y = apply_edit(x, Edit(fade_out_s=3.0), duration_s=10)
    assert np.abs(y[:, -10:]).max() < 1e-3
    assert np.abs(y[:, : SR]).max() > 0.29  # 앞부분은 그대로


def test_apply_edit_fade_in_starts_from_silence():
    x = tone(10)
    y = apply_edit(x, Edit(fade_in_s=3.0), duration_s=10)
    assert np.abs(y[:, :10]).max() < 1e-3
    assert np.abs(y[:, -SR:]).max() > 0.29  # 뒷부분은 그대로


def test_validate_edit_rejects_unknown_fade_in():
    with pytest.raises(ValueError):
        validate_edit(Edit(fade_in_s=4.0), 10)


# --- 가이드 MR ---

def test_guide_mix_keeps_only_a_little_vocal():
    mr = tone(2, amp=0.2, f=220)
    vocal = tone(2, amp=0.2, f=880)
    g = guide_mix(mr, vocal, vocal_db=-12.0)
    np.testing.assert_allclose(g, mr + 10 ** (-12 / 20) * vocal, atol=1e-6)


# --- 키 ---

@pytest.mark.parametrize("key,spare", [(0, -1), (-2, -3), (3, 2), (-6, None)])
def test_spare_key_is_one_lower_within_range(key, spare):
    assert spare_key(key) == spare


def test_output_names_are_ascii():
    names = output_names(-2)
    assert names == {
        "mr_wav": "wedding_mr_km2.wav",
        "mr_mp3": "wedding_mr_km2.mp3",
        "spare_mp3": "wedding_mr_spare_km3.mp3",
        "guide_mp3": "wedding_guide_km2.mp3",
        "preview_mp3": "wedding_preview_km2.mp3",
    }
    assert output_names(0)["mr_wav"] == "wedding_mr_k0.wav"
    assert "spare_mp3" not in output_names(-6)
    for n in output_names(3).values():
        assert n.isascii() and "+" not in n


# --- 음량 ---

def test_loudness_gain_raises_quiet_but_respects_peak():
    # 조용한 곡: 목표까지 올린다
    assert loudness_gain(lufs=-30.0, peak=0.05, target=-14.0, ceiling=0.89) == pytest.approx(10 ** (16 / 20))
    # 피크가 먼저 닿으면 거기서 멈춘다
    g = loudness_gain(lufs=-30.0, peak=0.5, target=-14.0, ceiling=0.89)
    assert g == pytest.approx(0.89 / 0.5)
    # 큰 곡은 줄인다
    assert loudness_gain(lufs=-8.0, peak=0.99, target=-14.0, ceiling=0.89) == pytest.approx(10 ** (-6 / 20))


@needs_ffmpeg
def test_measure_lufs_real_ffmpeg(tmp_path):
    p = tmp_path / "a.wav"
    write_wav(p, tone(5, amp=0.1, f=1000))
    a = measure_lufs(p)
    write_wav(p, tone(5, amp=0.2, f=1000))
    b = measure_lufs(p)
    assert b - a == pytest.approx(6.02, abs=0.3)


# --- 묶음 굽기 ---

@needs_ffmpeg
def test_render_package_writes_files_with_target_loudness(tmp_path):
    mr = tone(8, amp=0.02, f=220)  # 아주 조용한 MR
    vocal = tone(8, amp=0.02, f=660)
    write_wav(tmp_path / "mr.wav", mr)
    write_wav(tmp_path / "vocals.wav", vocal)
    shifted = []

    def fake_shift(src, dst, n):
        shifted.append((src.name, dst.name, n))
        _mp3(src, dst)  # 키는 그대로 두고 형식만 바꾸는 가짜 변환

    out = render_package(
        tmp_path / "mr.wav", tmp_path / "vocals.wav", tmp_path / "out",
        edit=Edit(keep=[(0.0, 3.0), (5.0, 8.0)], fade_out_s=3.0), key=0, guide_db=-12.0,
        shift=fake_shift,
    )
    assert set(out) == {"mr_wav", "mr_mp3", "spare_mp3", "guide_mp3", "preview_mp3"}
    for p in out.values():
        assert p.exists() and p.stat().st_size > 0
    y = load_audio(out["mr_wav"])
    assert y.shape[1] == pytest.approx(6 * SR - int(0.06 * SR), abs=2)
    assert np.abs(y).max() <= 0.9
    assert measure_lufs(out["mr_wav"]) > -20  # 조용한 곡을 키웠다
    assert [s[2] for s in shifted] == [-1]  # 원키: 예비본만 키 변환


def _mp3(src, dst):
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-b:a", "320k", str(dst)], check=True)


def _has_rubberband() -> bool:
    import subprocess
    if not shutil.which("ffmpeg"):
        return False
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return " rubberband " in out


@pytest.mark.skipif(not _has_rubberband(), reason="ffmpeg rubberband 필터 없음")
def test_render_package_real_key_shift_writes_wav_and_mp3(tmp_path):
    mr = tone(6, amp=0.1, f=220)
    write_wav(tmp_path / "mr.wav", mr)
    write_wav(tmp_path / "vocals.wav", tone(6, amp=0.1, f=660))
    out = render_package(tmp_path / "mr.wav", tmp_path / "vocals.wav", tmp_path / "out", edit=Edit(), key=-2)
    assert {p.name for p in out.values()} == {
        "wedding_mr_km2.wav", "wedding_mr_km2.mp3", "wedding_mr_spare_km3.mp3", "wedding_guide_km2.mp3",
        "wedding_preview_km2.mp3"}
    y = load_audio(out["mr_wav"])
    assert abs(y.shape[1] - mr.shape[1]) < SR * 0.05  # 키만 바뀌고 길이는 그대로
    assert not (tmp_path / "out" / "_work").exists()


# --- 미리듣기 워터마크 (대표 결정 12-14: 30초 미리듣기 대신 전곡 + 'Ladida Wedding' 소리) ---

def test_add_watermark_repeats_through_whole_song_and_stays_under_ceiling():
    from mrengine.wedding import WATERMARK_EVERY_S, WATERMARK_FIRST_S, add_watermark
    x = np.zeros((2, 60 * SR), dtype=np.float32)
    mark = np.ones((1, SR // 2), dtype=np.float32)
    y = add_watermark(x, mark)
    assert y.shape == x.shape
    assert np.abs(y).max() <= 0.89 + 1e-6
    starts = np.arange(WATERMARK_FIRST_S, 60 - 0.5, WATERMARK_EVERY_S)
    assert len(starts) >= 2
    for s0 in starts:  # 곡 끝까지 반복해서 들린다
        assert np.abs(y[:, int(s0 * SR) + 10]).max() > 0.01
    assert np.abs(y[:, int((starts[0] - 1) * SR)]).max() == 0  # 그 사이는 원래 소리


def test_watermark_asset_exists():
    from mrengine.wedding import load_watermark
    m = load_watermark()
    assert m.ndim == 2 and m.shape[1] > SR // 2


def test_output_names_include_preview():
    assert output_names(-2)["preview_mp3"] == "wedding_preview_km2.mp3"


# --- 빠르기 조절 ±10% (Advanced, 요금제 12-15) ---

def test_tempo_validation():
    validate_edit(Edit(tempo_pct=-10), 10.0)
    validate_edit(Edit(tempo_pct=5), 10.0)
    for bad in (11, -11, 2.5):
        with pytest.raises(ValueError):
            validate_edit(Edit(tempo_pct=bad), 10.0)


def test_output_names_mark_tempo():
    assert output_names(0, tempo_pct=-5)["mr_wav"] == "wedding_mr_k0_tm5.wav"
    assert output_names(2, tempo_pct=10)["spare_mp3"] == "wedding_mr_spare_kp1_tp10.mp3"
    assert output_names(0)["mr_wav"] == "wedding_mr_k0.wav"


def test_transform_args_tempo_only_and_both():
    from mrengine.keyshift import transform_args
    a = " ".join(transform_args(Path("a.wav"), Path("b.mp3"), 0, -10))
    assert "tempo=0.900000" in a and "pitch=1.000000" in a
    b = " ".join(transform_args(Path("a.wav"), Path("b.wav"), -2, 5))
    assert "tempo=1.050000" in b and "-b:a" not in b
    with pytest.raises(ValueError):
        transform_args(Path("a.wav"), Path("b.mp3"), 0, 0)


@pytest.mark.skipif(not _has_rubberband(), reason="ffmpeg rubberband 필터 없음")
def test_render_package_tempo_changes_length(tmp_path):
    mr = tone(6, amp=0.1, f=220)
    write_wav(tmp_path / "mr.wav", mr)
    write_wav(tmp_path / "vocals.wav", tone(6, amp=0.1, f=660))
    out = render_package(tmp_path / "mr.wav", tmp_path / "vocals.wav", tmp_path / "out",
                         edit=Edit(tempo_pct=-10), key=0)
    assert out["mr_wav"].name == "wedding_mr_k0_tm10.wav"
    y = load_audio(out["mr_wav"])
    assert y.shape[1] == pytest.approx(mr.shape[1] / 0.9, rel=0.02)  # 10% 느리게 = 길어짐

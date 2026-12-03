import json

import numpy as np
import pytest

from mrengine import analyze as an
from mrengine.audio_io import SR, write_mp3, write_wav


def _noise(seconds, amp=0.1, channels=1, seed=0):
    rng = np.random.default_rng(seed)
    return (amp * rng.standard_normal((channels, int(SR * seconds)))).astype(np.float32)


def _lowpass(x, hz):
    spec = np.fft.rfft(x, axis=1)
    f = np.fft.rfftfreq(x.shape[1], 1 / SR)
    spec[:, f > hz] = 0
    return np.fft.irfft(spec, n=x.shape[1], axis=1).astype(np.float32)


def test_cutoff_full_band_noise_is_near_nyquist():
    assert an.cutoff_hz(_noise(5)) > 21000


def test_cutoff_lowpassed_noise_is_near_16k():
    assert an.cutoff_hz(_lowpass(_noise(5), 16000)) == pytest.approx(16000, abs=300)


def test_lufs_997hz_sine():
    t = np.arange(SR * 5) / SR
    mono = (0.1 * np.sin(2 * np.pi * 997 * t)).astype(np.float32)[None, :]
    assert an.integrated_lufs(mono) == pytest.approx(-23.0, abs=0.3)
    stereo = np.repeat(mono, 2, axis=0)
    assert an.integrated_lufs(stereo) == pytest.approx(-20.0, abs=0.3)


def test_lufs_silence_is_none():
    assert an.integrated_lufs(np.zeros((1, SR * 2), np.float32)) is None


def test_signal_info_peak_and_clipping():
    x = _noise(2, amp=0.1)
    x[0, :441] = 1.0  # 1% 샘플이 꽉 참
    info = an.signal_info(x)
    assert info["peak_dbfs"] == pytest.approx(0.0, abs=0.01)
    assert info["clip_ratio"] == pytest.approx(441 / x.shape[1], rel=0.01)
    assert set(info) == {"cutoff_hz", "lufs", "peak_dbfs", "clip_ratio"}


def test_hollow_drop_is_about_6db():
    mr = _noise(30, amp=0.1)
    s, e = 10 * SR, 20 * SR
    mr[:, s:e] *= 0.5
    sections = [{"start_s": 10.0, "end_s": 20.0, "kind": "choir"}]
    med, mx = an.hollow_drop_db(mr, sections)
    assert med == pytest.approx(6.0, abs=0.3)
    assert mx == pytest.approx(6.0, abs=0.3)


def test_hollow_drop_none_without_sections():
    assert an.hollow_drop_db(_noise(5), []) == (None, None)


def test_a1_violation_ratio():
    mix = _noise(3)
    assert an.a1_violation_ratio(mix, mix * 0.5) == pytest.approx(0.0, abs=1e-3)
    assert an.a1_violation_ratio(mix, mix * 2.0) > 0.99


def test_quality_scores_from_report():
    mix = _noise(20)
    report = {
        "duration_s": 20.0,
        "sections": [
            {"start_s": 4.0, "end_s": 8.0, "kind": "choir"},
            {"start_s": 12.0, "end_s": 16.0, "kind": "lead"},
        ],
        "restore_amount": [0.2, 0.0],
        "residual_spans": [{"start_s": 5.0, "end_s": 6.0, "level_db": -20.0},
                           {"start_s": 13.0, "end_s": 14.0, "level_db": -24.0}],
    }
    q = an.quality(mix, mix * 0.5, report)
    assert q["leftover_vocal_ratio"] == pytest.approx(2 / 8)
    assert q["leftover_vocal_db"] == pytest.approx(-22.0)
    assert q["choir_ratio"] == pytest.approx(4 / 20)
    assert q["restore_amount_mean"] == pytest.approx(0.2)
    assert q["restore_amount_max"] == pytest.approx(0.2)
    assert q["a1_violation_ratio"] == pytest.approx(0.0, abs=1e-3)
    assert "hollow_drop_db_median" in q and "hollow_drop_db_max" in q


def test_quality_without_vocals_or_choir():
    mix = _noise(5)
    q = an.quality(mix, mix * 0.5, {"duration_s": 5.0, "sections": [], "restore_amount": [], "residual_spans": []})
    assert q["leftover_vocal_ratio"] is None
    assert q["leftover_vocal_db"] is None
    assert q["restore_amount_mean"] is None
    assert q["choir_ratio"] == 0.0


def test_probe_file_wav_and_mp3(tmp_path):
    x = _noise(1)
    wav = tmp_path / "a.wav"
    write_wav(wav, x)
    info = an.probe_file(wav)
    assert info["format"] == "wav"
    assert info["codec"] == "pcm_s16le"
    assert info["sample_rate"] == 44100
    assert info["channels"] == 1
    mp3 = tmp_path / "a.mp3"
    write_mp3(mp3, x)
    info = an.probe_file(mp3)
    assert info["codec"] == "mp3"
    assert info["bit_rate_kbps"] == pytest.approx(320, abs=5)


def test_analyze_has_no_file_name_and_is_coarse(tmp_path):
    x = _noise(23.4)
    path = tmp_path / "비밀곡 #1.wav"
    write_wav(path, x)
    report = {"duration_s": 23.4, "sections": [], "restore_amount": [], "residual_spans": []}
    out = an.analyze(path, x, x * 0.5, report)
    text = json.dumps(out, ensure_ascii=False)
    assert "비밀곡" not in text and str(tmp_path.name) not in text
    assert out["schema_version"] == an.SCHEMA_VERSION
    assert out["file_info"]["duration_10s"] == 20
    assert "error" not in out["quality"]
    # 거칠게 남긴다(분석 행을 작업과 짝짓기 어렵게): dB는 소수 둘째, 비율은 넷째 자리까지
    for k, v in out["quality"].items():
        if isinstance(v, float):
            assert v == round(v, 4 if "ratio" in k else 2)
    for k in ["lufs", "peak_dbfs"]:
        assert out["file_info"][k] == round(out["file_info"][k], 2)


def test_analyze_never_raises(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise ValueError(f"secret path {tmp_path}")

    monkeypatch.setattr(an, "quality", boom)
    x = _noise(2)
    path = tmp_path / "x.wav"
    write_wav(path, x)
    out = an.analyze(path, x, x, {"duration_s": 2.0})
    assert out["quality"] == {"error": "ValueError"}
    assert str(tmp_path) not in json.dumps(out)

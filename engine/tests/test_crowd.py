import json

import numpy as np
import pytest
import soundfile as sf

from conftest import FakeSeparator, rms
from mrengine.audio_io import SR, load_audio, write_wav
from mrengine.crowd import AudioSeparatorCrowd, remove_crowd
from mrengine.pipeline import PipelineConfig, run_pipeline


class _Remover:
    """입력에서 정해진 '관객' 신호를 빼서 돌려주는 가짜 관객 제거기."""

    name = "fake-crowd"

    def __init__(self, crowd=None, scale=1.0, fail=None):
        self.crowd, self.scale, self.fail = crowd, scale, fail
        self.calls = 0

    def separate_crowd(self, audio):
        self.calls += 1
        if self.fail:
            raise self.fail
        out = audio * self.scale
        if self.crowd is not None:
            out = out - self.crowd[:, : audio.shape[1]]
        return out


def test_remove_crowd_never_louder_than_input(tone):
    """모델이 입력보다 큰 소리를 내도 결과는 칸마다 입력 크기를 넘지 않는다(A1)."""
    x = tone(440, 2.0, 0.3)
    y, removed_db = remove_crowd(x, _Remover(scale=2.0))
    assert y.shape == x.shape
    assert rms(y) <= rms(x) * 1.01


def test_remove_crowd_takes_out_the_crowd(tone, band_noise):
    music = tone(440, 2.0, 0.3)
    crowd = band_noise(2000, 8000, 2.0, 0.2)
    y, removed_db = remove_crowd(music + crowd, _Remover(crowd=crowd))
    assert rms(y - music) < rms(crowd) * 0.05
    assert -15 < removed_db < 0


def test_audio_separator_crowd_returns_other_stem(tmp_path, tone):
    """audio-separator 출력 중 '(other)'(관객 없음)를 골라, 입력 배율·길이·채널을 맞춰 돌려준다."""
    seen = {}

    class _Sep:
        def separate(self, path):
            data, _ = sf.read(path, dtype="float32", always_2d=True)
            seen["peak"] = float(np.max(np.abs(data)))
            other = tmp_path / "w" / "input_(other)_crowd.wav"
            crowd = tmp_path / "w" / "input_(crowd)_crowd.wav"
            sf.write(other, data[:-10] * 0.5, SR, subtype="FLOAT")
            sf.write(crowd, data[:-10] * 0.5, SR, subtype="FLOAT")
            return [other.name, crowd.name]

    x = tone(440, 1.0, 1.8)  # 피크 1.8: 넣을 때 낮추고 나올 때 되돌린다
    sep = AudioSeparatorCrowd("m.ckpt", tmp_path, tmp_path / "w", _sep=_Sep())
    y = sep.separate_crowd(x)
    assert seen["peak"] <= 0.9 + 1e-4
    assert y.shape == x.shape
    np.testing.assert_allclose(y[:, : -10], x[:, : -10] * 0.5, atol=1e-4)
    assert not list((tmp_path / "w").glob("*.wav"))


def test_audio_separator_crowd_missing_stem_raises(tmp_path, tone):
    class _Sep:
        def separate(self, path):
            return []

    sep = AudioSeparatorCrowd("m.ckpt", tmp_path, tmp_path / "w", _sep=_Sep())
    with pytest.raises(RuntimeError):
        sep.separate_crowd(tone(440, 0.5))


# --- 파이프라인 ---


@pytest.fixture
def live(tmp_path, tone, band_noise):
    """반주(220Hz) + 보컬(800Hz, 2~4초) + 박수(넓은 대역 잡음, 4~6초)."""
    inst = tone(220, 6.0, 0.3)
    voc = np.zeros_like(inst)
    voc[:, 2 * SR : 4 * SR] = tone(800, 2.0, 0.3)
    crowd = np.zeros_like(inst)
    crowd[:, 4 * SR :] = band_noise(2000, 9000, 2.0, 0.2)
    mix = inst + voc + crowd
    path = tmp_path / "in.wav"
    write_wav(path, mix)
    seps = [FakeSeparator(voc, inst + crowd, name="a"), FakeSeparator(voc, inst + crowd, name="b")]
    return path, seps, crowd


def test_pipeline_removes_crowd_from_mr_only(tmp_path, live):
    path, seps, crowd = live
    out = tmp_path / "o"
    rem = _Remover(crowd=crowd)
    rep = run_pipeline(path, out, seps, PipelineConfig(write_mp3=False), crowd=rem)
    assert rem.calls == 1
    mr = load_audio(out / "mr_restored.wav")
    base = load_audio(out / "mr_baseline.wav")
    g = 10 ** (rep["final_gain_db"] / 20)
    tail = slice(4 * SR + 2048, 6 * SR - 2048)
    inst = base - crowd * g  # 관객 제거 전 MR(=기준선)에서 박수를 뺀 것
    assert rms(mr[:, tail] - inst[:, tail]) < rms(crowd[:, tail] * g) * 0.3  # 박수가 빠졌다
    # 보컬 트랙은 관객 제거 전 MR 기준(박수가 보컬로 넘어가지 않는다)
    voc = load_audio(out / "vocals.wav")
    assert rms(voc[:, tail]) < 0.02
    assert rep["crowd_removed_db"] < -3
    assert "crowd" in rep["timings_s"]
    on_disk = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert on_disk["crowd_removed_db"] == rep["crowd_removed_db"]
    assert g > 0


def test_pipeline_crowd_failure_keeps_mr(tmp_path, live):
    path, seps, _ = live
    out = tmp_path / "o"
    rep = run_pipeline(path, out, seps, PipelineConfig(write_mp3=False), crowd=_Remover(fail=RuntimeError("x")))
    assert (out / "mr_restored.wav").exists()
    assert rep["crowd_skipped"] == "engine_error"
    assert rep["crowd_error"] == "RuntimeError"
    assert "crowd_removed_db" not in rep


def test_pipeline_without_crowd_has_no_crowd_keys(tmp_path, live):
    path, seps, _ = live
    rep = run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False))
    assert "crowd_removed_db" not in rep and "crowd" not in rep["timings_s"]


def test_pipeline_crowd_disabled_by_config(tmp_path, live):
    path, seps, crowd = live
    rem = _Remover(crowd=crowd)
    rep = run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False, crowd=False), crowd=rem)
    assert rem.calls == 0 and "crowd_removed_db" not in rep


def test_pipeline_writes_removed_crowd_as_track(tmp_path, live):
    """결과 믹서의 '관객 소리' 트랙(12-14 대표: S/M으로 다시 들을 수 있게). MR + 관객 소리 = 관객 제거 전 MR."""
    path, seps, crowd = live
    out = tmp_path / "o"
    rep = run_pipeline(path, out, seps, PipelineConfig(write_mp3=False), crowd=_Remover(crowd=crowd))
    g = 10 ** (rep["final_gain_db"] / 20)
    tail = slice(4 * SR + 2048, 6 * SR - 2048)
    removed = load_audio(out / "crowd.wav")
    assert removed.shape == load_audio(out / "mr_restored.wav").shape
    assert rms(removed[:, tail] - crowd[:, tail] * g) < rms(crowd[:, tail] * g) * 0.3
    head = slice(2048, 2 * SR)
    assert rms(removed[:, head]) < 0.01  # 박수 없는 곳은 거의 조용하다


def test_pipeline_without_crowd_writes_no_crowd_track(tmp_path, live):
    path, seps, _ = live
    run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False))
    assert not (tmp_path / "o" / "crowd.wav").exists()

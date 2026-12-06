import numpy as np
import pytest
import soundfile as sf

from mrengine.audio_io import SR
from mrengine.stems import STEM_MODEL, STEM_NAMES, DemucsSplitter, split_restored


class FakeSplitter:
    """모델 원 출력을 흉내 낸다. 합이 입력과 같지 않게 일부러 난수를 섞는다."""

    name = "fake-splitter"

    def __init__(self, channels=None, length_delta=0, keys=("drums", "bass", "other", "vocals"), seed=0):
        self.channels = channels
        self.length_delta = length_delta
        self.keys = keys
        self.rng = np.random.default_rng(seed)

    def split(self, mix):
        c = self.channels or mix.shape[0]
        n = mix.shape[1] + self.length_delta
        return {k: (self.rng.standard_normal((c, n)) * 0.1).astype(np.float32) for k in self.keys}


def _mix(channels=2, seconds=1.0, seed=1):
    rng = np.random.default_rng(seed)
    return (rng.standard_normal((channels, int(seconds * SR))) * 0.2).astype(np.float32)


def test_split_sums_to_restored():
    restored = _mix()
    out = split_restored(restored, FakeSplitter())
    assert set(out) == set(STEM_NAMES) == {"drums", "bass", "other"}
    assert np.max(np.abs(sum(out.values()) - restored)) < 1e-5
    for x in out.values():
        assert x.dtype == np.float32


def test_split_mono_input_keeps_one_channel():
    restored = _mix(channels=1)
    out = split_restored(restored, FakeSplitter(channels=2))
    for x in out.values():
        assert x.shape == restored.shape
    assert np.max(np.abs(sum(out.values()) - restored)) < 1e-5


def test_split_fixes_length_mismatch():
    restored = _mix(seconds=0.5)
    out = split_restored(restored, FakeSplitter(length_delta=-37))
    for x in out.values():
        assert x.shape == restored.shape
    assert np.max(np.abs(sum(out.values()) - restored)) < 1e-5


def test_split_missing_bass_raises():
    with pytest.raises(RuntimeError):
        split_restored(_mix(), FakeSplitter(keys=("drums", "other", "vocals")))


class _FakeLibDemucs:
    """audio-separator Separator 대역: work_dir에 4스템 WAV를 쓰고 파일 이름 목록을 돌려준다."""

    def __init__(self, out_dir):
        self.out_dir = out_dir
        self.seen_input = None

    def separate(self, path):
        self.seen_input = path
        data, _ = sf.read(path, dtype="float32", always_2d=True)
        names = []
        for kind, k in (("Drums", 0.1), ("Bass", 0.2), ("Other", 0.3), ("Vocals", 0.4)):
            name = f"input_({kind})_htdemucs.wav"
            sf.write(str(self.out_dir / name), data * k, SR, subtype="FLOAT")
            names.append(name)
        return names


def test_demucs_splitter_parses_stem_files(tmp_path):
    work = tmp_path / "w"
    work.mkdir()
    lib = _FakeLibDemucs(work)
    sp = DemucsSplitter(STEM_MODEL, tmp_path / "m", work, _sep=lib)
    mix = _mix() * 8  # 피크가 1을 넘는 입력도 원래 크기로 돌아와야 한다
    out = sp.split(mix)
    assert set(out) == {"drums", "bass", "other", "vocals"}
    np.testing.assert_allclose(out["bass"], mix * 0.2, atol=1e-4)
    assert lib.seen_input.endswith("input.wav")
    assert list(work.iterdir()) == []


@pytest.mark.gpu
def test_demucs_real_model_smoke(tmp_path, tone, band_noise):
    from mrengine.separate import MODEL_DIR

    mix = np.repeat(tone(55, 10.0, 0.3) + band_noise(2000, 8000, 10.0, 0.2), 2, axis=0)
    sp = DemucsSplitter(STEM_MODEL, MODEL_DIR, tmp_path / "w")
    raw = sp.split(mix)
    assert len(raw) >= 4 and {"drums", "bass"} <= set(raw)
    out = split_restored(mix, sp)
    for x in out.values():
        assert x.shape == mix.shape
    assert np.max(np.abs(sum(out.values()) - mix)) < 1e-5

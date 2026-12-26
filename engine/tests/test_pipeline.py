import json

import numpy as np
import pytest

from conftest import FakeSeparator
from mrengine.audio_io import SR, load_audio, write_wav
from mrengine.pipeline import PipelineConfig, run_pipeline, separate_all


def _song(tone, band_noise, channels=1, seconds=12.0):
    """0~4초 반주만, 4~8초 넓은 대역 보컬(합창 유사), 8~12초 좁은 보컬(lead 유사)."""
    inst = tone(220, seconds, 0.3) + tone(330, seconds, 0.2)
    voc = np.zeros_like(inst)
    n4 = 4 * SR
    voc[:, n4 : 2 * n4] = band_noise(300, 6000, 4, 0.3)
    voc[:, 2 * n4 : 3 * n4] = tone(800, 4, 0.3)
    if channels == 2:
        inst, voc = np.repeat(inst, 2, axis=0), np.repeat(voc, 2, axis=0)
    return inst + voc, voc, inst


@pytest.fixture
def song(tmp_path, tone, band_noise):
    def make(channels=1, vocals_zero=False):
        mix, voc, inst = _song(tone, band_noise, channels)
        if vocals_zero:
            mix, voc = inst.copy(), np.zeros_like(inst)
        path = tmp_path / "in.wav"
        write_wav(path, mix)
        seps = [FakeSeparator(voc, inst, name="a"), FakeSeparator(voc, inst, name="b")]
        return path, seps

    return make


def test_pipeline_writes_all_outputs(tmp_path, song):
    path, seps = song()
    out = tmp_path / "out"
    rep = run_pipeline(path, out, seps)
    for f in ["mr_baseline.wav", "mr_restored.wav", "mr_baseline.mp3", "mr_restored.mp3", "vocals.wav", "vocals.mp3", "report.json"]:
        assert (out / f).exists()
    on_disk = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert on_disk == {k: v for k, v in rep.items() if k != "analysis"}


def test_pipeline_returns_analysis_but_keeps_it_out_of_report_file(tmp_path, song):
    """분석은 사용자와 끊어 따로 저장한다(대표 결정 2026-12-04). 결과 폴더의 report.json에는 넣지 않는다."""
    path, seps = song(2)
    out = tmp_path / "out"
    rep = run_pipeline(path, out, seps, PipelineConfig(write_mp3=False))
    a = rep["analysis"]
    assert a["schema_version"] == 1
    assert "error" not in a["quality"]
    assert a["file_info"]["format"] == "wav"
    assert a["quality"]["a1_violation_ratio"] is not None
    assert "analysis" not in json.loads((out / "report.json").read_text(encoding="utf-8"))


def test_pipeline_skips_mp3_when_disabled(tmp_path, song):
    path, seps = song()
    run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False))
    assert (tmp_path / "o" / "mr_restored.wav").exists()
    assert not (tmp_path / "o" / "mr_restored.mp3").exists()


@pytest.mark.parametrize("channels", [1, 2])
def test_pipeline_preserves_length_and_channels(tmp_path, song, channels):
    path, seps = song(channels)
    n = load_audio(path).shape[1]
    run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False))
    for f in ["mr_baseline.wav", "mr_restored.wav"]:
        a = load_audio(tmp_path / "o" / f)
        assert a.shape == (channels, n)


def test_pipeline_no_vocal_sections_returns_baseline(tmp_path, song):
    path, seps = song(vocals_zero=True)
    rep = run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False))
    assert rep["sections"] == []
    a = load_audio(tmp_path / "o" / "mr_baseline.wav")
    b = load_audio(tmp_path / "o" / "mr_restored.wav")
    np.testing.assert_allclose(a, b, atol=1e-3)


def test_report_has_required_keys(tmp_path, song):
    path, seps = song()
    rep = run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False))
    for k in ["input", "duration_s", "channels", "models", "config", "sections", "section_gains_db", "final_gain_db", "constants",
              "restore_amount", "residual_spans", "timings_s"]:
        assert k in rep
    assert rep["models"] == ["a", "b"]
    assert rep["channels"] == 1
    assert rep["duration_s"] == pytest.approx(12.0, abs=0.01)
    assert len(rep["sections"]) >= 1
    assert len(rep["section_gains_db"]) == len(rep["restore_amount"]) == len(rep["sections"])
    assert set(rep["timings_s"]) == {"load", "separate", "ensemble", "sections", "restore", "loudness",
                                     "residual", "write"}
    assert rep["config"]["strength"] == 0.5
    assert rep["final_gain_db"] <= 0.0
    assert {"sections", "restore", "loudness", "residual", "separate"} <= set(rep["constants"])
    assert rep["constants"]["sections"]["V_RATIO_THRESHOLD"] == 0.12
    assert rep["constants"]["residual"]["reduction"] == 0.8


def test_reusing_stems_skips_separation(tmp_path, song):
    path, seps = song()
    stems = separate_all(load_audio(path), seps)
    assert [s.calls for s in seps] == [1, 1]
    rep = run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False), stems=stems)
    assert rep["timings_s"]["separate"] == 0.0
    assert rep["models"] == ["a", "b"]
    # 잔여 스캔이 첫 분리기를 한 번 더 부르는 것 외에 재분리는 없다.
    assert seps[1].calls == 1 and seps[0].calls == 2


def test_residual_disabled_skips_rescan(tmp_path, song):
    path, seps = song()
    stems = separate_all(load_audio(path), seps)
    rep = run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False, residual=False), stems=stems)
    assert [s.calls for s in seps] == [1, 1]  # 잔여 스캔용 재분리가 없다
    assert rep["residual_spans"] == []
    assert rep["config"]["residual"] is False



def test_finalize_pair_uses_one_scale_for_both():
    """음량 보정으로 restored 피크만 커져도 두 파일을 같은 배율로 낮춰야 같은 시각 A/B 비교가 공정하다."""
    from mrengine.pipeline import finalize_pair

    base = np.full((2, 100), 0.5, dtype=np.float32)
    rest = base.copy()
    rest[:, 50:] = 2.0  # 보정된 구간
    b, r = finalize_pair(base, rest)
    assert b.shape == r.shape == (2, 100)
    assert np.abs(r).max() <= 10 ** (-1 / 20) + 1e-6
    np.testing.assert_allclose(r[:, :50], b[:, :50])  # 보정 밖은 그대로 같다
    np.testing.assert_allclose(r[:, 50:] / b[:, 50:], 4.0, rtol=1e-6)


def test_pipeline_stops_when_canceled(tmp_path, song):
    from mrengine.pipeline import JobCanceled

    path, seps = song()
    with pytest.raises(JobCanceled):
        run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False), should_stop=lambda: True)
    assert [s.calls for s in seps] == [0, 0]  # 불러온 직후 멈춰 분리를 돌리지 않는다
    assert not (tmp_path / "o" / "mr_restored.wav").exists()


@pytest.mark.parametrize("channels", [1, 2])
def test_vocals_plus_restored_is_the_mix(tmp_path, song, channels):
    """결과 화면 믹서: 보컬과 MR을 둘 다 켜면 원곡(같은 배율)이 된다."""
    path, seps = song(channels)
    rep = run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False))
    mix = load_audio(path)
    voc = load_audio(tmp_path / "o" / "vocals.wav")
    mr = load_audio(tmp_path / "o" / "mr_restored.wav")
    assert voc.shape == mix.shape
    g = 10 ** (rep["final_gain_db"] / 20)
    np.testing.assert_allclose(voc + mr, mix * g, atol=2e-3)


# --- 악기 분리(Stem) 단계 ---

LIMIT = 10 ** (-1 / 20)


class _Splitter:
    """복구 MR을 일정 비율로 나누는 가짜 Stem 분리기. loud면 트랙 피크가 MR보다 커서 추가 배율이 걸린다."""

    name = "fake-stem"

    def __init__(self, loud=False, fail=None, on_split=None):
        self.loud = loud
        self.fail = fail
        self.on_split = on_split
        self.calls = 0

    def split(self, mix):
        self.calls += 1
        if self.on_split:
            self.on_split()
        if self.fail:
            raise self.fail
        k = 3.0 if self.loud else 0.3
        return {"drums": mix * k, "bass": mix * 0.2, "other": mix * 0.1, "vocals": mix * 0.05}


@pytest.fixture
def mp3_capture(monkeypatch):
    """write_mp3를 가로채 배열을 받아 두고 빈 파일만 쓴다(MP3 오차 없이 합을 확인하기 위해)."""
    import mrengine.pipeline as pl

    got = {}

    def fake(path, audio):
        got[path.name] = np.array(audio)
        path.write_bytes(b"x")

    monkeypatch.setattr(pl, "write_mp3", fake)
    return got


@pytest.mark.parametrize("loud", [False, True])
@pytest.mark.parametrize("channels", [1, 2])
def test_pipeline_writes_stems_that_sum_to_restored(tmp_path, song, mp3_capture, loud, channels):
    path, seps = song(channels)
    out = tmp_path / "o"
    rep = run_pipeline(path, out, seps, stem_splitter=_Splitter(loud=loud))
    for f in ["drums.mp3", "bass.mp3", "other.mp3"]:
        assert (out / f).exists()
    mr = load_audio(out / "mr_restored.wav")
    extra = 10 ** (rep["stems_extra_gain_db"] / 20)
    assert rep["stems_extra_gain_db"] <= 0
    assert (rep["stems_extra_gain_db"] < -0.1) == loud
    tracks = [mp3_capture[f"{k}.mp3"] for k in ("drums", "bass", "other")]
    for t in tracks:
        assert t.shape == mr.shape
    assert np.max(np.abs(sum(tracks) - mr * extra)) < 1e-3
    voc = mp3_capture["vocals.mp3"]
    for x in tracks + [voc]:
        assert float(np.max(np.abs(x))) <= LIMIT + 1e-6
    # 4트랙을 다 켜면 원곡(같은 배율), vocals.wav도 같은 배율로 덮어썼다
    mix = load_audio(path)
    g = 10 ** (rep["final_gain_db"] / 20)
    np.testing.assert_allclose(voc + sum(tracks), mix * g * extra, atol=2e-3)
    np.testing.assert_allclose(load_audio(out / "vocals.wav"), voc, atol=2e-4)
    assert "stems" in rep["timings_s"]
    assert "stems_skipped" not in rep
    on_disk = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert on_disk["stems_extra_gain_db"] == rep["stems_extra_gain_db"]


def test_pipeline_stem_failure_keeps_mr(tmp_path, song):
    path, seps = song()
    out = tmp_path / "o"
    rep = run_pipeline(path, out, seps, stem_splitter=_Splitter(fail=RuntimeError("boom")))
    assert (out / "mr_restored.wav").exists() and (out / "vocals.mp3").exists()
    for f in ["drums.mp3", "bass.mp3", "other.mp3"]:
        assert not (out / f).exists()
    assert rep["stems_skipped"] == "engine_error"
    assert rep["stems_error"] == "RuntimeError"
    assert "stems_extra_gain_db" not in rep


def test_cancel_during_stems_propagates(tmp_path, song):
    from mrengine.pipeline import JobCanceled

    path, seps = song()
    state = {"split": False}

    def mark():
        state["split"] = True

    sp = _Splitter(on_split=mark)
    with pytest.raises(JobCanceled):
        run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False),
                     should_stop=lambda: state["split"], stem_splitter=sp)
    assert sp.calls == 1


def test_cancel_raised_inside_splitter_is_not_swallowed(tmp_path, song):
    from mrengine.pipeline import JobCanceled

    path, seps = song()
    with pytest.raises(JobCanceled):
        run_pipeline(path, tmp_path / "o", seps, PipelineConfig(write_mp3=False),
                     stem_splitter=_Splitter(fail=JobCanceled()))


def test_pipeline_without_splitter_unchanged(tmp_path, song):
    path, seps = song()
    out = tmp_path / "o"
    rep = run_pipeline(path, out, seps)
    for f in ["drums.mp3", "bass.mp3", "other.mp3"]:
        assert not (out / f).exists()
    assert "stems_skipped" not in rep and "stems_extra_gain_db" not in rep
    assert "stems" not in rep["timings_s"]
    assert (out / "vocals.mp3").exists()


class _Inst:
    """가짜 악기 추출기: 입력의 일정 비율을 돌려준다(실패 옵션)."""

    def __init__(self, k, fail=False):
        self.k, self.fail = k, fail

    def extract(self, x):
        if self.fail:
            raise RuntimeError("inst boom")
        return (x * self.k).astype(np.float32)


def test_pipeline_writes_six_tracks_with_instruments(tmp_path, song, mp3_capture):
    path, seps = song(2)
    out = tmp_path / "o"
    inst = {"piano": _Inst(0.5), "strings": _Inst(0.5)}
    rep = run_pipeline(path, out, seps, stem_splitter=_Splitter(), instruments=inst)
    names = ("drums", "bass", "piano", "strings", "other")
    for k in names:
        assert (out / f"{k}.mp3").exists()
    mr = load_audio(out / "mr_restored.wav")
    extra = 10 ** (rep["stems_extra_gain_db"] / 20)
    tracks = [mp3_capture[f"{k}.mp3"] for k in names]
    assert np.max(np.abs(sum(tracks) - mr * extra)) < 1e-3
    # 피아노는 원래 '그 밖'의 절반, 현악은 나머지의 절반
    np.testing.assert_allclose(mp3_capture["piano.mp3"], mp3_capture["strings.mp3"] * 2, atol=1e-4)
    assert "instruments_error" not in rep


def test_pipeline_instrument_failure_falls_back_to_four_tracks(tmp_path, song, mp3_capture):
    path, seps = song(2)
    out = tmp_path / "o"
    inst = {"piano": _Inst(0.5), "strings": _Inst(0.5, fail=True)}
    rep = run_pipeline(path, out, seps, stem_splitter=_Splitter(), instruments=inst)
    for k in ("drums", "bass", "other"):
        assert (out / f"{k}.mp3").exists()
    assert not (out / "piano.mp3").exists() and not (out / "strings.mp3").exists()
    assert rep["instruments_error"] == "RuntimeError"
    assert "stems_skipped" not in rep


def test_pipeline_writes_only_requested_stem_tracks(tmp_path, song, mp3_capture):
    """악보 작업(12-26): 고른 트랙만 MP3로 쓴다. 드럼·베이스는 분리만 하고 쓰지 않는다."""
    path, seps = song()
    out = tmp_path / "o"
    rep = run_pipeline(path, out, seps, stem_splitter=_Splitter(), stem_tracks=("other",))
    assert (out / "other.mp3").exists()
    assert not (out / "drums.mp3").exists() and not (out / "bass.mp3").exists()
    assert (out / "vocals.mp3").exists() and "stems_skipped" not in rep

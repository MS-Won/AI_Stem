"""Stem v2: 피아노·현악 추출(우리 Mel-RoFormer 미세조정본). 가짜 모델로 합 보정·길이·채널을 확인한다."""
import numpy as np
import pytest
import torch

from mrengine.instruments import RoformerExtractor, split_instruments


class HalfModel(torch.nn.Module):
    """입력의 절반을 '목표 악기'로 돌려주는 가짜 모델. 출력 모양 (1, 2, n)."""

    def forward(self, x):
        return x * 0.5


def _x(ch=2, n=44100 * 3, seed=0):
    return np.random.default_rng(seed).standard_normal((ch, n)).astype(np.float32) * 0.1


def _ex(name="piano", chunk=44100):
    return RoformerExtractor(name, weights=None, device="cpu", _model=HalfModel(), chunk=chunk)


@pytest.mark.parametrize("n", [44100 * 3, 44100 * 2 + 123, 1000])
def test_extract_keeps_length_and_overlap_add_is_exact(n):
    x = _x(n=n)
    y = _ex().extract(x)
    assert y.shape == x.shape and y.dtype == np.float32
    np.testing.assert_allclose(y, x * 0.5, atol=1e-5)  # 겹쳐 더하기 창 정규화가 맞으면 정확히 절반


def test_extract_mono_returns_mono():
    x = _x(ch=1)
    y = _ex().extract(x)
    assert y.shape == x.shape
    np.testing.assert_allclose(y, x * 0.5, atol=1e-5)


def test_split_instruments_sums_to_other_in_order():
    other = _x()
    out = split_instruments(other, {"piano": _ex("piano"), "strings": _ex("strings")})
    assert list(out) == ["piano", "strings", "other"]
    np.testing.assert_allclose(out["piano"], other * 0.5, atol=1e-5)
    np.testing.assert_allclose(out["strings"], other * 0.25, atol=1e-5)  # 피아노를 뺀 나머지에서 뽑는다
    np.testing.assert_allclose(sum(out.values()), other, atol=1e-5)

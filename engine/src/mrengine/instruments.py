"""Stem v2: '그 밖' 트랙에서 피아노·현악을 뽑는다 (2026-12-11, 대표 결정 12-10).

모델: Kim Mel-Band RoFormer(MIT) 구조에 연구소가 상업 사용 가능한 데이터로만 미세조정한 가중치
(피아노 pno1, 현악 str5; engine/MODELS.md). 출력은 입력에서 나온 것뿐이고(A1),
split_instruments가 합 보정으로 피아노 + 현악 + 새 그 밖 = 원래 그 밖을 정확히 맞춘다.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

MODEL_DIR = Path(__file__).resolve().parents[2] / "models"
CFG = MODEL_DIR / "vocals_mel_band_roformer.yaml"
# 현악(stem_strings.pt, str5)은 12-13 대표 판정으로 뺐다: 솔로로 들으면 일렉기타가 섞이고 현악 대부분은 '그 밖'에 남음.
# 다시 학습(기타·신스를 '현악 아님'으로)해 청취 합격하면 여기에 되돌린다.
INSTRUMENT_WEIGHTS = {"piano": "stem_piano.pt"}
CHUNK = 352800  # 8초, 연구 추론과 같다


def _load_cfg(path: Path) -> dict:
    import yaml

    class Loader(yaml.SafeLoader):
        pass

    Loader.add_constructor("tag:yaml.org,2002:python/tuple", lambda l, n: tuple(l.construct_sequence(n)))
    return yaml.load(path.read_text(), Loader=Loader)["model"]


class RoformerExtractor:
    """악기 하나를 뽑는 Mel-RoFormer. 생성 때 한 번 로드해 재사용한다. `_model`은 테스트용."""

    def __init__(self, name: str, weights: Path | None, device: str = "cuda", _model=None, chunk: int = CHUNK):
        import torch

        self.name, self.device, self.chunk = name, device, chunk
        if _model is None:
            from audio_separator.separator.uvr_lib_v5.roformer.mel_band_roformer import MelBandRoformer

            _model = MelBandRoformer(**_load_cfg(CFG))
            sd = torch.load(weights, map_location="cpu", weights_only=True)
            _model.load_state_dict({k: v.float() for k, v in sd.items()}, strict=True)
        self.model = _model.to(device).eval()

    def extract(self, x: np.ndarray) -> np.ndarray:
        """x (ch, n) -> 목표 악기 (ch, n). 50% 겹침, 삼각 창 겹쳐 더하기."""
        import torch

        ch, n = x.shape
        st = np.repeat(x, 2, 0) if ch == 1 else x[:2]
        chunk, hop = self.chunk, self.chunk // 2
        pad = chunk
        z = np.pad(st.astype(np.float32), ((0, 0), (pad, pad + chunk)))
        out = np.zeros_like(z)
        wsum = np.zeros(z.shape[1], np.float32)
        win = np.bartlett(chunk + 2)[1:-1].astype(np.float32)
        with torch.no_grad():
            for s in range(0, z.shape[1] - chunk + 1, hop):
                seg = torch.from_numpy(np.ascontiguousarray(z[:, s:s + chunk])[None]).to(self.device)
                if self.device == "cuda":
                    with torch.autocast("cuda", dtype=torch.float16):
                        y = self.model(seg)
                else:
                    y = self.model(seg)
                y = y.float().cpu().numpy()[0]
                if y.ndim == 3:
                    y = y[0]
                out[:, s:s + chunk] += y[:, :chunk] * win
                wsum[s:s + chunk] += win
        out = (out / np.maximum(wsum, 1e-6))[:, pad:pad + n]
        if ch == 1:
            out = out.mean(0, keepdims=True)
        return np.ascontiguousarray(out, dtype=np.float32)


def split_instruments(other: np.ndarray, extractors: dict[str, RoformerExtractor]) -> dict[str, np.ndarray]:
    """extractors 순서대로 뽑고, 남은 것에서 다음을 뽑는다. 마지막 'other' = 남은 것(합 보정)."""
    rest = other.astype(np.float32)
    out: dict[str, np.ndarray] = {}
    for name, ex in extractors.items():
        y = ex.extract(rest)
        out[name] = y
        rest = (rest - y).astype(np.float32)
    out["other"] = rest
    return out


def load_instruments(device: str = "cuda", model_dir: Path = MODEL_DIR) -> dict[str, RoformerExtractor] | None:
    """가중치 파일이 모두 있으면 로드(지금은 피아노만). 하나라도 없으면 None(Stem은 4트랙)."""
    paths = {k: model_dir / f for k, f in INSTRUMENT_WEIGHTS.items()}
    if not all(p.exists() for p in paths.values()):
        return None
    return {k: RoformerExtractor(k, p, device) for k, p in paths.items()}

"""현악 분리 연구 공용 (연구소 2026-12-08).

- 외부 BS-Roformer(MSST 형식) 체크포인트 로드와 조각 추론
- 청취 구간 입력 만들기: 원곡 구간 / 복구 MR 구간 / htdemucs 'other'(= 지금 Stem의 '그 밖')
운영 모델 파일(engine/models)은 읽기만 한다. GPU는 운영 워커와 같이 쓰므로 메모리 상한을 건다.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import yaml

ENGINE = Path(__file__).resolve().parents[2]
ROOT = ENGINE.parent
SR = 44100
OUT = ENGINE / "out" / "research" / "strings2"
INP = OUT / "inputs"
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(ENGINE / "scripts"))


def cap_gpu(frac: float = 0.45):
    """운영 워커를 지키려고 이 프로세스의 GPU 메모리 상한을 건다(12GB * frac)."""
    torch.cuda.set_per_process_memory_fraction(frac, 0)


def _yaml(p):
    class L(yaml.SafeLoader):
        pass
    L.add_constructor("tag:yaml.org,2002:python/tuple", lambda l, n: tuple(l.construct_sequence(n)))
    return yaml.load(Path(p).read_text(encoding="utf-8"), Loader=L)


def load_bsr(cfg_path, ckpt_path):
    from audio_separator.separator.uvr_lib_v5.roformer.bs_roformer import BSRoformer
    cfg = _yaml(cfg_path)
    mc = dict(cfg["model"])
    for k in ["linear_transformer_depth"]:
        mc.setdefault(k, 0)
    m = BSRoformer(**mc)
    sd = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    if isinstance(sd, dict) and "state_dict" in sd:
        sd = sd["state_dict"]
    m.load_state_dict(sd, strict=True)
    inst = cfg["training"]["instruments"]
    return m.eval(), inst, int(cfg["audio"]["chunk_size"])


@torch.no_grad()
def sep_chunked(model, mix: np.ndarray, chunk: int, n_out: int, device="cuda") -> np.ndarray:
    """mix (2, n) -> (n_out, 2, n). 50% 겹침, 삼각 창, fp16."""
    hop = chunk // 2
    n = mix.shape[1]
    x = np.pad(mix, ((0, 0), (chunk, 2 * chunk)))
    out = np.zeros((n_out,) + x.shape, np.float32)
    wsum = np.zeros(x.shape[1], np.float32)
    win = np.bartlett(chunk + 2)[1:-1].astype(np.float32)
    for s in range(0, x.shape[1] - chunk + 1, hop):
        seg = torch.from_numpy(np.ascontiguousarray(x[:, s:s + chunk])[None]).to(device)
        with torch.autocast("cuda", dtype=torch.float16):
            y = model(seg)
        y = y.float().cpu().numpy()[0]
        if y.ndim == 2:
            y = y[None]
        if y.shape[-1] < chunk:
            y = np.pad(y, ((0, 0), (0, 0), (0, chunk - y.shape[-1])))
        out[:, :, s:s + chunk] += y[:, :, :chunk] * win
        wsum[s:s + chunk] += win
    out /= np.maximum(wsum, 1e-6)
    return out[:, :, chunk:chunk + n]


def write(p: Path, y: np.ndarray):
    p.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(p), np.clip(y, -1, 1).T, SR, subtype="PCM_16")


def read(p: Path) -> np.ndarray:
    x, sr = sf.read(str(p), dtype="float32", always_2d=True)
    assert sr == SR, (p, sr)
    return x.T


# 청취 구간: sid -> (시작초, 끝초). s09·s16은 어젯밤(12-07)과 같은 입력(stem6 htdemucs_other)을 그대로 쓴다.
CLIPS = {"s09": (10.0, 40.0), "s16": (190.0, 220.0)}


def song_path(sid: str) -> Path:
    idx = json.loads((ENGINE / "out" / "listening" / "index.json").read_text(encoding="utf-8"))
    return ROOT / idx[sid]

# 오늘 추가한 현악 뚜렷한 곡(gilliaan 현악 모델로 곡 전체를 10초 창으로 훑어 고름, ext_models.py --scan)
NEW_CLIPS = {"s00": (205.0, 235.0), "s20": (120.0, 150.0)}  # 낡은 침대(Test AR) 3:25~3:55, 히브리 노예들의 합창 2:00~2:30
ALL_CLIPS = {**CLIPS, **NEW_CLIPS}


def other_input(sid: str) -> np.ndarray:
    """현악 모델 입력 = 지금 Stem의 '그 밖'(htdemucs other). s09·s16은 어젯밤 파일 그대로."""
    if sid in CLIPS:
        return read(ENGINE / "out" / "research" / "stem6" / sid / "htdemucs_other.wav")
    return read(INP / sid / "htdemucs_other.wav")

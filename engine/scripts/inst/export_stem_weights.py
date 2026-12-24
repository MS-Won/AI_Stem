"""운영 Stem v2용 가중치 내보내기(12-11): 연구 체크포인트에서 모델만 fp16으로 (옵티마이저 제외).

    cd engine && .venv/Scripts/python scripts/inst/export_stem_weights.py

피아노 = pno2 keep_12000(12-24 교체: 악보 기준·누출 검사 모두 pno1 이상, 연구 기록 결과 5·6. 이전 pno1 keep_24000은
models/stem_piano_pno1.pt로 백업), 현악 = str5 step_14000(r1 12-08, str6은 접음).
출력 engine/models/stem_piano.pt, stem_strings.pt (커밋 안 함). 라이선스는 engine/MODELS.md.
"""
import hashlib
from pathlib import Path

import torch

ENGINE = Path(__file__).resolve().parents[2]
SRC = {"stem_piano.pt": "models/research_ft/pno2/keep_12000.pt", "stem_strings.pt": "models/research_ft/str5/step_14000.pt"}
for dst, src in SRC.items():
    ck = torch.load(ENGINE / src, map_location="cpu", weights_only=False)
    sd = ck["model"] if "model" in ck else ck
    sd = {k: v.half() if v.is_floating_point() else v for k, v in sd.items()}
    out = ENGINE / "models" / dst
    torch.save(sd, out)
    print(dst, "<-", src, f"{out.stat().st_size / 1e6:.0f}MB", hashlib.sha256(out.read_bytes()).hexdigest()[:16])

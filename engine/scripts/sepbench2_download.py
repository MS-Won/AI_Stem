"""2차 분리 벤치마크용 모델 받기 (연구소 2026-12-06). 가중치는 engine/models/ (커밋 금지).
    cd engine && .venv/Scripts/python scripts/sepbench2_download.py
"""
import sys
import time
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sepbench2 import NEW_MODELS  # noqa: E402

from audio_separator.separator import Separator  # noqa: E402

s = Separator(model_file_dir=str(ENGINE / "models"), output_dir=str(ENGINE / "out" / "research" / "sepbench2" / "_w"), log_level=30)
for m in NEW_MODELS:
    t = time.time()
    try:
        s.download_model_files(m)
        print(f"OK {m} {time.time()-t:.0f}s", flush=True)
    except Exception as e:
        print(f"FAIL {m}: {e}", flush=True)

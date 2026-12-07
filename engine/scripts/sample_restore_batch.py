"""sample_restore.py 갈래 실행을 여러 구간에 돌리고 요약 한 줄씩 출력한다.
    .venv/Scripts/python scripts/sample_restore_batch.py melody "s02 43 52" "s17 65 78" [key=val ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sample_restore as S  # noqa: E402

KEYS = ["sid", "t0", "pool_beats", "target_beats", "filled_beats", "chroma_fit_now", "chroma_fit_restored",
        "hits_in_seg", "hits_used", "hit_deficit_db_med_now", "hit_deficit_db_med_restored",
        "active_frac_seg", "harm_gain_db_k2_8",
        "bands_now_vs_mix", "bands_restored_vs_mix", "lowjumps", "leak_now", "leak_restored", "clicks"]


def main():
    cmd = sys.argv[1]
    segs = [a for a in sys.argv[2:] if "=" not in a]
    kw = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
    kw = {k: (float(v) if v.replace(".", "").replace("-", "").isdigit() else v) for k, v in kw.items()}
    fn = getattr(S, f"run_{cmd}")
    for seg in segs:
        sid, t0, t1 = seg.split()
        try:
            m = fn(sid, float(t0), float(t1), **kw)
        except Exception as e:  # 한 구간 실패해도 계속
            print("FAIL", seg, repr(e), flush=True)
            continue
        print("RESULT", {k: m[k] for k in KEYS if k in m}, flush=True)


if __name__ == "__main__":
    main()

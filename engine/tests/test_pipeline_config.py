"""운영 기본 설정 (12-10 대표 결정)."""
from mrengine.pipeline import PipelineConfig


def test_choir_loudness_cap_is_1_5_db():
    # 동호회 합창 시험지(정답 MR 5곡): 상한 6dB는 합창 구간 MR을 정답보다 +1.8dB 키우고 SDR 6.7dB,
    # 1.5dB는 -0.3dB·SDR 10.8dB로 정답에 가장 가까움. 대표 청취 확인 후 1.5로 확정.
    assert PipelineConfig().max_gain_db == 1.5

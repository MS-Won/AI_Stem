# 할 일

## Phase 1 웹 MVP (2026-11-26 ~ 2026-12-10) — `docs/superpowers/specs/2026-11-26-ms-audio-org-design.md` §8
- [x] 0단계: 운영 체계 (docs/company, 에이전트 5개, CLAUDE.md 규칙, 첫 보고서)
  - [x] phase0-engine → main 병합·push (2026-11-26)
  - [ ] 평일 아침 푸시 알림 예약 (GitHub 연결 대기)
- [x] 1단계 디자인팀: 브랜드 기초 + 시안 3개 → 대표 승인 (2026-11-30)
- [x] 2단계 개발팀: web/ 뼈대, Supabase 스키마, 소셜 로그인, RLS, 업로드 (2026-12-02, https://ai-stem.vercel.app) — 계획서 `plans/2026-11-30-phase1-stage2-web-skeleton.md`
  - [x] Task 0 대표 준비 (2026-12-02)
  - [x] Task 1 뼈대·토큰·파일 검사
  - [x] Task 2 스키마·RLS (원격 적용, verify:rls 22/22 통과, 2026-12-02)
  - [x] Task 3 Google 로그인 (실제 로그인·크레딧 2 확인, 2026-12-02)
  - [x] Task 4 업로드·작업 목록 (실제 업로드·크레딧 차감 확인, 2026-12-02)
  - [x] 11-29 재포지셔닝(3박스 랜딩) 커밋과 합치기 (2026-12-02)
  - [x] Task 5 Vercel 배포 (배포 URL에서 로그인·업로드 확인)
- [ ] 3단계 개발팀: 대표 PC 워커와 작업 흐름, 24시간 삭제, 모델 라이선스 확인
- [ ] 4단계 개발팀: 승인된 시안으로 화면 구현
- [ ] 5단계 품질팀: 배포 URL에서 낡은 침대 끝에서 끝까지 → 무료 Beta 출시
- [ ] 출시 전: 대표 계정 테스트 크레딧 100(2026-12-02 설정) 정리 여부 결정
- [ ] (대표) 사업자등록·통신판매업 신고 — Phase 2 결제의 선행 조건

## Phase 2 (Beta 직후, `docs/company/roadmap.md`)
- [ ] 결제 연결(크레딧 구매)
- [ ] 볼륨 밸런싱 v1 (LUFS)
- [ ] 악기 분리 v1 (htdemucs 4트랙)

# Phase 0 MR 엔진 (종료)

- [x] Task 1: 엔진 뼈대, 작업 문서, 오디오 입출력
- [x] Task 2: STFT 공통 함수와 앙상블 (왕복 복원 atol 1e-4, 프레임 중심 시각 검증, avg/min_mag/max_mag 테스트 8개 통과, 전체 13 passed)
- [x] Task 3: 분리 백엔드 (audio-separator Python API 래퍼, 단위 5개 + gpu 3개 통과. BS-RoFormer 1297 + htdemucs_ft를 실제 30초 구간으로 GPU 실행 확인: 25.0s/1.6GB, 11.6s/1.0GB. 라이선스는 MODELS.md, 일부 unknown)
- [x] Task 4: 보컬·합창 구간 검출 (합성곡에서 choir 3~6초·lead 6~9초 검출, 무음/0.3초 블립 제외, frames_mask 포함 테스트 7개 통과. 임계값은 sections.py 상수, Task 9에서 실제 곡 조정. 리뷰 반영(R7): 합창 위주 곡 대비 절대 폭 3kHz + 20% 백분위 기준, 활성 프레임만 choir 판정, 테스트 10개)
- [x] Task 5: 합창 구간 반주 복구 (합성 구멍 실험에서 1kHz 대역 복구 strength=1.0 → 원래의 99.5%(구멍 10%), 0.5 → 54.9%. 구간 밖 샘플 불변, I' 칸별 |I'|<=|M| 정확 보장(restore_choir_bins), 재합성 후 초과는 조밀 노이즈 픽스처에서 악화 없음·두 픽스처 모두 R9 초과 에너지 기준 통과, 270초 스테레오 7~8초/피크 1.7GB, 전체 36 passed)
- [x] Task 6: 구간 음량 복구와 최종 안전 처리 (합성 -6dB 하락 구간에서 게인 5~6dB·구간/바깥 음량차 1dB 미만, -15dB 하락은 게인 정확히 6.0 상한, lead 구간 불변, 올리기만 함, 기준 구간 0.5초 미만이면 0dB, finalize 피크 -1dBFS 이하·작은 신호 불변·무음 처리, 전체 44 passed)
- [x] Task 7: 잔여 보컬 스캔과 감쇄 (2~3초에만 보컬이 섞인 합성 MR에서 구간 1개(2~3초) 검출, 분리기 호출 1회, 구간 밖 샘플 비트 동일, 보컬 0이면 입력 그대로·spans 빈 목록, 무음 MR 처리, FakeSeparator는 conftest에 추가, 전체 48 passed)
- [x] Task 8: 파이프라인, report.json, CLI (FakeSeparator 테스트 7개 통과, 전체 55 passed. separate_all/stems 재사용(R4)으로 분리 1회만 호출 확인. 실제 곡 14번(274초 스테레오) 스모크: 5개 파일 생성, 구간 53개(합창 29), 총 658초, GPU 최대 4355MiB(기준 1117 포함). 합창 구간 평균 복구량이 0.000~0.014로 매우 작음, 잔여 스캔이 270초로 가장 느림 -> Task 9에서 조정)
- [ ] Task 9: Phase 0 일괄 처리, 비교 자료, 청취 판정
  - [x] Step 1: `engine/scripts/phase0_batch.py` (분리 캐시 stems_cache/*.npy, 탐색 조합은 잔여 스캔 생략(`PipelineConfig.residual=False`), 최종 조합만 잔여 스캔, compare.png, 한국어 listening_sheet.md, `--reuse`) + 진단 스크립트 `phase0_diagnose.py`
  - [x] Step 2: 3곡 실행 (곡별 시간은 docs/STATE.md). 최종 리뷰 수정 후 3곡 모두 곡별 실행으로 재생성 완료
  - [x] Step 3: 검출 임계값 1차 조정 (V_RATIO 0.25→0.12, 활성 평활 0.5→1.5초, choir 평활 4초 분리, 폭 배수 1.5→1.4. 합창 구간 수 14/29/53 → 16/22/13, 조각 구간 감소). 전체 58 passed
  - [x] Step 4: 사용자 청취 판정 — 낡은 침대 만족, 새 #13 만족(2026-11-26), 유봉 라이브 불만족(분리 모델 끊김)
  - [x] 분리 모델 교체 실험 (`scripts/model_trial.py`, 후보 3개. 라이브 끊김 해결 못 함: 유봉 59~72 vs Gaudio 25, htdemucs 40)
  - [x] 라이브 음원 대응 결정: 끊김 보정(앞뒤 MR 이어 붙이기) 시험 → 청취상 해결 안 됨 → 연구 과제로 이관, 지속 모니터링 (2026-11-26)
  - [x] Step 5: 커밋
  - [x] Step 6: 판정에 따른 분기 → Phase 0 종료, 웹툴 MVP로 진행

## Phase 1 진입 조건 (최종 리뷰 결과, 2026-11-24)
- [ ] BS-RoFormer(`DEFAULT_MODELS[0]`) 라이선스 확인 또는 대체 모델 선택 (MODELS.md에 unknown 있음)
- [ ] 작업별(per-job) work_dir: 지금은 `input.wav` 이름이 고정이라 동시 작업 시 충돌
- [ ] ffmpeg 실패 시 stderr를 오류 메시지에 포함
- [ ] sections/envelope 메모리 (긴 곡·동시 작업 시 RAM 2~3GB/곡)
- [ ] 잔여 스캔 비용 (전체 시간의 약 45%) 줄이기 또는 선택 사항으로
- [ ] 음량 목표 결정: "원곡 음량 흐름 따르기"(현재, 원곡보다 커질 수 있음) vs "잃어버린 반주만 복구"
- 참고: Review Focus 2에서 계획한 테스트 이름은 `test_normalize_stems_restores_mono_from_stereo` + gpu 유니코드 테스트가 대신 다룬다.

## 연구 과제 (지속)
- [ ] 처리 속도 개선 (2026-12-02 대표 추가). 현재 곡당 8~11분(RTX 3060): 분리 약 55%, 잔여 스캔 약 45%. 후보: 잔여 스캔 축소·선택화, 분리 모델 수/구간 조정, 반정밀도(FP16), 모델 상주로 로드 시간 제거(워커는 이미 상주). 품질은 청취 판정으로 유지 확인
- [ ] 라이브 음원 끊김: 끊김 수 지표가 청취 판정과 어긋남. 귀로 들리는 문제를 잡는 지표부터 다시 정의
- [ ] mute 구간 복구를 "주변 시간대 악기음 샘플링"으로 다시 설계 (대표 아이디어, 2026-11-29). 지금 엔진은 '같은 시간대 원곡-보컬 잔차' 복구(restore.py)만 함. **Phase 1 QA 통과 후에 다시 꺼내 보고할 것 (2026-12-02 대표 결정).**

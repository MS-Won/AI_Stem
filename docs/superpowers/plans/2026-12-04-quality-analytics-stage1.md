# 품질 분석 1단계 구현 계획

- 설계서: `docs/superpowers/specs/2026-12-03-quality-data-analysis-design.md` 1단계(4.1 파일 정보, 4.2 품질 점수, 5 저장, 6의 `/admin/quality` 기본 표)
- 대표 결정(2026-12-04): 분석 기록은 사용자 정보와 끊는다. `user_id`·`job_id` 등 사용자에 이어지는 키를 저장하지 않는다. 파일 이름도 저장하지 않는다. 음원은 보관하지 않고 처리 중 수치만.

## 설계서와 달라지는 점 (대표 결정 반영)
| 설계서 | 이 계획 | 이유 |
|---|---|---|
| `job_analysis.job_id` PK, jobs on delete cascade | 무작위 `id` PK, jobs 참조 없음. 1년 정리는 `purge_old_jobs`에서 `created_on` 기준으로 함께 지움 | 사용자와 끊기 |
| `created_at timestamptz` | `created_on date`(서울 날짜) | 완료 시각으로 jobs와 다시 짝짓기 어렵게 |
| `report["analysis"]`를 jobs.report에 저장 | 워커가 `analysis`를 report에서 빼서 `save_analysis`로 따로 저장. report.json 파일에도 안 들어감 | jobs.report와 결과 폴더의 report.json은 사용자에 이어진다 |
| 관리 화면 "아쉬워요 비율" | 1단계에서는 빼고 표시하지 않음 | 피드백은 job에 이어져 있어 분석 행과 짝지을 수 없다. 사람 판단과의 일치(4.5)는 대표 결정 필요 |
| "장르 × 음원 종류" 표 | 1단계는 "입력 품질(코덱·차단 주파수) × 합창 유무" | 장르는 2단계 |

수치도 짝짓기 단서가 되지 않게 거칠게 저장한다: 길이는 10초 단위, 비율·dB는 소수 둘째 자리.
그래도 관리자가 두 표를 일부러 맞춰 보면 대략 짝지을 수 있다(길이·날짜·합창 비율). 완전한 익명화는 아니며 "조인하지 않는다"는 운영 규칙과 함께 간다.

## Task 1 엔진 `analyze.py` (TDD)
- `file_info(path)`: ffprobe 코덱·형식·비트레이트·샘플레이트·채널. 파일 이름·경로 없음.
- `signal_info(mix)`: 고음역 차단 주파수, 통합 음량(LUFS, BS.1770 게이트), 피크 dBFS, 클리핑 비율.
- `quality(mix, restored, report)`: `leftover_vocal_ratio`, `leftover_vocal_db`, `hollow_drop_db`(중앙값·최댓값), `restore_amount`(평균·최댓값), `a1_violation_ratio`, `choir_ratio`.
- `analyze(...)`는 실패해도 예외를 내지 않고 `quality.error`에 예외 종류만 남긴다(메시지에 경로가 들어갈 수 있어서).
- 합성 신호 테스트: 6dB 낮춘 MR → hollow ≈ 6, 16kHz 저역 통과 → 차단 ≈ 16k, 997Hz 사인 진폭 0.1 → 약 -23 LUFS, 원곡보다 큰 칸 → A1 비율.

## Task 2 파이프라인·워커
- `run_pipeline`이 결과 파일·report.json을 쓴 뒤 분석해 반환 dict에만 `analysis`를 붙인다.
- 워커: `report.pop("analysis")` → `complete` → `save_analysis`(실패해도 작업은 완료, 로그에 작업 번호 없이 경고).
- `JobStore.save_analysis`, `SupabaseJobStore.save_analysis`(RPC).

## Task 3 DB 마이그레이션(파일만, 적용은 대표 승인 뒤)
- `job_analysis` 표, `save_analysis` RPC(service_role만), `admin_quality(p_days)`(관리자만), `purge_old_jobs` 확장(1년 지난 분석 행 삭제).
- `verify-rls.mjs`에 anon·일반 사용자 차단 확인 추가.

## Task 4 웹 `/admin/quality`
- `web/src/lib/quality-stats.ts`: 입력 품질 분류, 묶음 집계(곡 수·평균 점수), 가장 나쁜 조합 5개. Vitest.
- `/admin/quality?days=7|30|all` 서버 컴포넌트, `/admin`에서 링크.

# Stem v2: 피아노·현악 트랙 추가 — 계획 (2026-12-11)

대표 결정(12-10): 피아노 pno1 합격, 현악은 str5 유지, 기타 접음 → Stem을 **보컬·드럼·베이스·피아노·현악·그 밖** 6트랙으로.
근거 `listening/rounds/2026-12-10-*/verdict.md`, `docs/company/decisions.md` 12-10.

## 원칙
- 반목표 A1: 트랙은 모두 복구 MR에서 나온다. 합 보정: 드럼 + 베이스 + 피아노 + 현악 + 그 밖 = 복구 MR(정확히).
- Stem은 덤: 피아노·현악 모델이 없거나 실패하면 지금처럼 4트랙(드럼·베이스·그 밖)으로 간다. 작업은 실패하지 않는다.
- 예전 작업(피아노·현악 파일 없음)은 화면에서 지금처럼 4트랙.
- 연구 조건과 같게: 피아노 입력 = 지금 Stem '그 밖', 현악 입력 = 그 밖 − 피아노(r1의 str5 입력 = 6s 그 밖과 같은 자리).

## 엔진 (engine/)
1. `src/mrengine/instruments.py` (새)
   - `RoformerExtractor(name, weights, device, _model=None)`: Kim Mel-RoFormer 구조(`models/vocals_mel_band_roformer.yaml`) + 우리 가중치(모델만). `extract(x) -> (ch, n)`: 8초 조각, 50% 겹침, 삼각 창(연구 `ft_common.separate_vocals`와 같음), fp16. 모노 입력은 2채널로 넣고 입력 채널 수로 돌림. 길이 = 입력 길이.
   - `split_instruments(other, extractors) -> dict`: 순서대로 뽑고 남은 것에서 다음을 뽑는다. `piano = ex_p(other)`, `strings = ex_s(other - piano)`, `other_new = other - piano - strings`.
   - 테스트(`tests/test_instruments.py`): 가짜 모델로 합 보정(최대 오차 < 1e-5), 길이·채널 유지, 모노 입력, 조각 경계(입력 < 조각, 입력 = 조각의 정수배 아님).
2. `stems.py`: `split_restored(restored, splitter, instruments=None)` — instruments가 있으면 '그 밖'을 다시 나눠 `piano`, `strings` 키 추가. 실패하면 4트랙으로 되돌아감(`instruments_error` 기록). `STEM_NAMES`는 4트랙 그대로, `EXTRA_STEMS = ("piano", "strings")`.
3. `pipeline._write_stems`: 있는 트랙만 MP3로(`piano.mp3`, `strings.mp3`), 같은 추가 배율 체계 유지.
4. `worker/process.py`: `OUTPUTS`·`STEM_KEYS`에 `piano_mp3`, `strings_mp3`(선택 항목, 파일 없으면 건너뜀).
5. `worker/main.py`: 시작 때 `load_instruments()` — `models/stem_piano.pt`, `models/stem_strings.pt`가 있으면 로드, 없거나 실패하면 None(로그만).
6. 가중치 내보내기 `scripts/inst/export_stem_weights.py`: `pno1/keep_XXXXX.pt`·`str5/step_14000.pt`에서 `model`만 fp16으로 저장(옵티마이저 제외). `engine/MODELS.md`에 출처·데이터 라이선스(Kim MIT + 상업 가능 데이터만, 법무 문서 링크).

## 웹 (web/)
1. `lib/job-view.ts`: `Track`에 `piano`, `strings`. `hasStems`는 지금처럼 4개 필수, `stemTracks(paths)`가 있는 트랙만 순서대로 돌려줌(보컬·드럼·베이스·피아노·현악·그 밖). `DOWNLOAD_ORDER`에 `piano_mp3`·`strings_mp3`(그 밖 앞).
2. `dict.ts`: ko "피아노"/"현악", en "Piano"/"Strings", 다운로드 라벨.
3. `jobs/[id]/page.tsx`·`ab-player.tsx`: 있는 트랙만 믹서 줄로.
4. 테스트(vitest): `stemTracks` 6트랙/4트랙, 다운로드 순서.
5. `/stem` 페이지·검색용 페이지 문구에서 "드럼·베이스·그 밖" → 피아노·현악 언급(사실만).

## 반영 순서
엔진 테스트 → 실제 곡 스모크(낡은 침대 + 시험지 1곡: 처리 시간·GPU·RAM, 6트랙 합 = MR) → 웹 테스트·빌드 → 워커 재시작(대표 승인 받음 12-10 "추천대로 진행") → push(배포) → 실제 작업 1건으로 결과 화면 확인.

## 리스크
- GPU·RAM: RoFormer 2개 상주(각 약 0.5GB fp16). RAM 16GB에선 학습과 동시에 돌리지 않는다(32GB 교체 예정).
- 처리 시간: 곡당 +1분 안팎 예상 → 스모크에서 실측.
- 저장소: 작업당 MP3 2개(약 +17MB) → 70% 넘으면 Stem 전체 건너뜀(기존 규칙).

# Ladida Score 1차: 피아노 악보 (설계)

대표 지시(12-23): "악보 연구 계속, 내가 꼭 필요한 부분 아니면 기능 완성해 보자." → 대표 확인 없이 진행 가능한 범위로 설계한다.

## 무엇을, 왜
- Ladida Score = Sound(악기 분리)로 떼어 낸 악기를 AI가 악보로 옮겨 주는 기능(대표 12-19).
- 1차는 **피아노만**. 연구 결과(`docs/company/research/2026-12-19-piano-transcription.md`): 피아노는 Transkun으로 "훨씬 깔끔"(대표 판정), 보컬은 쓸 수 없음(비브라토·음정), 베이스는 판정 전.
- 결과는 정직하게 **"AI 초안"** — PDF로 보고, MusicXML을 무료 MuseScore에서 고쳐 쓰게 한다.

## 목표 / 하지 않을 것
- 목표: Sound 작업 결과 화면에 피아노 악보(페이지 그림·악보대로 연주한 소리·PDF·MusicXML·MIDI 받기).
- 하지 않음: 보컬·베이스·드럼 악보, 화면 안 편집기, 별도 결제(Beta 무료), 합창 4성부.
- 반목표: 피아노가 거의 없는 곡에 엉터리 악보를 내놓는 것 → 음이 적으면 만들지 않고 이유를 보여 준다.

## 제약
- **DB 변경 없음**(원격 마이그레이션은 대표 승인 필요). `jobs.output_paths`는 자유 jsonb라 악보 파일 경로를 그대로 넣는다. 웹의 받기 목록은 모르는 키를 무시한다.
- 운영 금지 모델(BS-Roformer-SW, htdemucs_6s)은 쓰지 않는다. 채보는 Transkun(MIT), 악보 그리기는 MuseScore 4(별도 프로그램으로 실행).
- 워커 가상환경의 CUDA torch를 건드리지 않는다: transkun은 `--no-deps`로 설치, torchaudio는 쓰는 함수 하나(melscale_fbanks)만 엔진 안의 대체 모듈로 채운다.

## 방법(검토한 길)
1. **(채택) Sound 작업 안에서 자동으로 만든다.** 마이그레이션 없이 오늘 배포 가능. 단점: Sound 작업이 1~2분 길어짐 → 음이 적으면 건너뛰고, 실패해도 작업은 완료.
2. 결과 화면의 "악보 만들기" 버튼 → 별도 요청 표(key_requests처럼). 더 나은 사용 흐름이지만 마이그레이션(대표 승인) 필요 → 2차로.
3. Score 전용 업로드 작업 종류('score'). 역시 마이그레이션 필요 → 2차.

## 처리 흐름 (엔진 `mrengine/score/`)
1. 입력: Sound 결과 폴더의 `piano.mp3`, `other.mp3`, `mr_restored.wav`.
2. 채보 D(연구에서 고른 방식): A = 분리 피아노 채보, B = (피아노+그 밖) 채보. B의 음 중 A에 같은 음(50ms 안)이 있거나, 그 구간에서 분리 피아노가 (피아노+그 밖)보다 12dB 이상 작으면(분리기가 피아노를 놓친 구간) 남긴다.
3. 음이 40개 미만이면 `report.score_skipped = "no_piano"`.
4. 박: 복구 MR(드럼 포함)에서 librosa 박 찾기, 135 BPM 넘으면 반으로(연구 12-20). 4/4 고정(대표: 카레 4/4).
5. 16분음표 격자로 맞추고 가운데 도(60) 기준 오른손/왼손, 조성 분석 → MusicXML(music21).
6. MuseScore: PDF, 페이지 PNG(최대 12쪽), 악보 연주 MP3. MIDI는 채보 결과 그대로.
7. 실패·시간 초과는 `report.score_skipped = "error"`, 작업은 완료.

## 출력 키 (`output_paths`)
`score_pdf`, `score_musicxml`, `score_midi`, `score_mp3`, `score_page_1`…`score_page_N`. `report.score = {tempo, key, notes, pages}`.

## 화면
- 작업 결과 화면(/app/jobs/[id])에 "피아노 악보 (AI 초안)" 칸: 페이지 그림, 악보대로 연주한 소리, PDF·MusicXML·MIDI 받기, 안내("AI가 만든 초안이에요. MusicXML을 무료 MuseScore에서 열어 고쳐 쓰세요", 개인 연습용).
- `score_skipped = no_piano`면 "피아노가 거의 없는 곡이라 악보를 만들지 않았어요."
- /stem 소개·메인 카드에 "피아노 악보도 함께(AI 초안, Beta)" 한 줄.

## 빌더에게 남긴 것
- 쪽수 상한·시간 제한 값, 안내 문구의 세부 표현, 영어 화면 문구.

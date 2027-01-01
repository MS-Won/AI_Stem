# 콘텐츠 성과 추적표

설계: `docs/superpowers/specs/2026-12-28-marketing-automation-design.md` §E. 글마다 게시일과 7·14·28일 뒤 색인 여부·노출·클릭·평균 순위를 적는다. 판정 규칙은 설계 §E 참고(28일 미색인→링크 보강/합치기, 8~20위→본문 보강, 노출 큰데 클릭 0→제목 수정, 겹치면 합치고 301).

**2026-12-29 초기화**: 기존 글·페이지를 전부 등록한다. 서치콘솔 API 키가 아직 없어(§0-4) 숫자 칸은 비워 둔다 — 키가 생기면 진단기가 `docs/company/marketing/metrics/`에서 읽어 이 표를 채운다.

## 가이드 글 (`/guides/<slug>`)

| 글 | 게시일 | 7일 | 14일 | 28일 | 판정 | 비고 |
|---|---|---|---|---|---|---|
| worship-song-piano-sheet-music | 2027-01-01 | | | | | |
| piano-sheet-music-from-audio | 2026-12-27 | | | | | |
| drum-sheet-music-from-song | 2026-12-27 | | | | | |
| instrumental-version-copyright | 2026-12-06 (12-28 /mr-copyright Q&A 합침) | | | | | 옛 /mr-copyright·/mr-copyright-qa는 이 글로 301 |
| worship-backing-tracks | 2026-12-06 | | | | | |
| musical-theatre-backing-tracks | 2026-12-06 | | | | | |
| backing-track-from-existing-song | 2026-12-06 | | | | | |
| choir-backing-track-from-recording | 2026-12-06 | | | | | |
| choir-mr-sounds-empty | 2026-12-04 | | | | | |

## 검색용 랜딩 페이지

| 페이지 | 주소 | 첫 배포 | 7일 | 14일 | 28일 | 판정 | 비고 |
|---|---|---|---|---|---|---|---|
| MR 키 조절 | /mr-key | 2026-12-08 | | | | | |
| 드럼 연습용 MR | /drum-mr | 2026-12-08 | | | | | |
| 축가 MR | /wedding-mr | 2026-12-08 | | | | | 한국어는 /wedding으로도 유입 |
| 베이스 추출 | /bass-extract | 2026-12-08 | | | | | |
| MR·AR·Stem 뜻 | /mr-meaning | 2026-12-08 | | | | | |
| 찬양 MR | /hymn-mr | 2026-12-08 | | | | | |

## 검색 제외(비교용, 판정 대상 아님)
- /voice-cut, /stem, /balance — 2026-12-28 얇은 페이지로 noindex 처리(`docs/company/marketing/search/2026-12-28.md`). 이 표에 올리지 않는다.

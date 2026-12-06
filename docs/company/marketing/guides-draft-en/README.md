# 영어 가이드 초안 5편 (2026-12-06, 마케팅팀) — 아직 사이트에 올리지 않음

본문 파일은 `web/content/guides/en/<slug>.md` 형식 그대로(머리말 없음, `##` 소제목, 내부 링크 `/en/...`).
게시하려면 `web/src/lib/guide-list.ts` 맨 위 주석 절차(파일 4개)를 따른다. **사이트 규칙상 한국어판이 함께 있어야 테스트가 통과한다(이번엔 영어판만 씀).**

## 게시 전 확인
- 5번(`instrumental-version-copyright`)은 **법무 검토 필수**. 맨 위 검토 상자는 게시 전에 지운다.
- 1~4번 글은 서로, 그리고 5번 글로 링크한다(`/en/guides/instrumental-version-copyright`). 5번이 늦게 올라가면 그 링크를 잠시 빼거나 함께 올린다.
- 엔진 설명은 "복구 단계를 넣었다 / 원곡 믹스에 있던 소리만 쓴다 / 결과는 곡에 따라 다르다"까지만 썼다. 비교 주장·경쟁사 이름 없음. 유튜브 추출은 권하지 않음.
- 출판사·면허 기관 이름은 넣지 않았다(사실 확인 부담과 광고처럼 보이는 것 피함).

## guide-list.ts에 넣을 `en` 값 (게시 순서 1→5, 날짜는 게시일로)

| # | slug | title | description | 노리는 검색어(구글 자동완성 미국, 2026-12-06, 월간 검색 수 확인 못 함) |
|---|---|---|---|---|
| 1 | `choir-backing-track-from-recording` | How to Make a Choir Backing Track From a Recording | No accompaniment track for your choir piece? Check for an official one first, then learn how to make a rehearsal backing track from a recording and keep the choir sections from sounding thin. | choir backing tracks, choir accompaniment tracks |
| 2 | `backing-track-from-existing-song` | How to Make a Backing Track From an Existing Song | Make an instrumental version of a song yourself: choosing the right file, removing vocals with AI, checking the result, changing the key and exporting in the right format. | how to make a backing track from an existing song, make an instrumental version of a song |
| 3 | `musical-theatre-backing-tracks` | Musical Theatre Backing Tracks: What to Do When You Can't Find One | Audition or exam coming up and no backing track? Check what is required, find an official track, record a pianist, or make a practice track from a cast recording. | musical theatre backing tracks, musical theatre accompaniment tracks |
| 4 | `worship-backing-tracks` | Worship Backing Tracks for Songs That Don't Have One | Official tracks and multitracks first, church licences second, and when nothing exists, how to make a rehearsal track for your worship team from a studio recording. | worship backing tracks |
| 5 | `instrumental-version-copyright` | Is an Instrumental Version of a Song Copyrighted? A Plain-English Guide | Removing the vocals doesn't make a song free to use. A plain-English look at composition and recording rights, practice vs. public use, and common myths. Not legal advice. | is an instrumental version of a song copyrighted |

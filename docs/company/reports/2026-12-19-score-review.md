# Ladida Score 검토 보고서 (2026-12-19, 기획실)

대표 정의: **Score = Ladida Sound에서 분리한 악기를 AI가 악보로 그려 주는 기능.**
조사 범위: 기술(공개 모델·라이선스), 경쟁 서비스·가격, 국내 수요·대체재, 저작권, 우리 상황에서의 수익성.

## 한 줄 결론
- **가능성:** 악기별 **초안 악보**는 지금 기술로 만들 수 있다. 다만 **그대로 연주 가능한 완성 악보**는 세계 최고 서비스들도 아직 못 만든다. "AI 초안 + 사람이 다듬는 편집 파일(MusicXML)"로 정직하게 내야 한다.
- **수익성:** Score 단독으로 큰돈을 벌기는 어렵다(해외는 무료 사용량이 넉넉하다). 대신 ① 국내에는 한국어로 된 AI 채보 서비스가 사실상 없어 빈자리가 있고, ② "베이스 악보·드럼 악보·악보 추출" 같은 **새 검색 유입**을 가져올 수 있고, ③ Sound 유료 플랜을 사게 만드는 이유가 된다. 이 세 가지가 Score의 가치다.
- **권장:** 바로 화면부터 만들지 말고, **반나절짜리 버리는 실험**으로 우리 분리 트랙에서 악보가 쓸 만하게 나오는지 대표가 먼저 눈으로 판정 → 통과하면 **베이스·피아노·멜로디 3종**만으로 2주 안에 내놓는다.

## 1. 우리에게 이미 있는 것
- Sound(지금 Lab)는 보컬·드럼·베이스·그 밖, 그리고 피아노·현악 모델이 있으면 피아노·현악까지 나눈다(`engine/src/mrengine/stems.py`). 채보 모델은 **악기 하나씩 들어올 때 가장 잘 된다**(Basic Pitch 설명서: "works best on one instrument at a time"). 그래서 분리 → 채보 순서는 맞는 방향이다.
- 같은 구조를 해외 Klangio가 이미 "Transcription Studio"(풀밴드 녹음 → 악기 8개 동시 채보)로 팔고 있다. 아이디어 자체는 증명돼 있고, 우리만의 것은 아니다.

## 2. 악기별 가능성 (현실 판단)
| 악기 | 가능성 | 이유 |
|---|---|---|
| 피아노 | 높음 | 가장 많이 연구된 분야. Transkun(MIT, 확인 필요)이 MAESTRO 기준 최고 수준. 단, 깨끗한 피아노 독주 기준이고 우리 트랙은 분리 잡음이 섞여 정확도가 떨어진다. 양손 나누기·박자 정리는 별도 작업 |
| 베이스 | 높음 | 대부분 한 음씩 연주해 음 높이 찾기가 쉽다. Basic Pitch(Apache 2.0, 확인됨). 베이스 탭도 가능. 국내에 AI 베이스 채보 상용 서비스 근거 없음 |
| 보컬 멜로디 | 중간 | 한 음씩이지만 비브라토·꺾기 때문에 음표로 정리하기 어렵다. 로드맵의 첫 후보(멜로디+코드 리드시트)가 여기 |
| 코드 | 중간~높음 | 전체 MR에서 코드 찾기는 성숙한 기술(Moises·Chordify가 이미 제공). 찬양팀은 코드 악보를 가장 많이 쓴다 |
| 드럼 | 중간 | ADTOF가 최고 수준이지만 5가지 소리(킥·스네어·하이햇 등)만 구분. 코드 라이선스 확인 못 함 |
| 기타·현악·'그 밖' | 낮음 | 여러 음·여러 악기가 섞여 있다. '그 밖' 트랙은 악기가 섞여 있어 악보로 못 만든다 |
| 합창 4성부 | 매우 낮음 | 로드맵 판단 유지(지금 기술로 비현실적) |

**숨은 큰 작업:** AI가 내놓는 건 MIDI(언제 어떤 음이 울렸나)이고, 악보는 그다음 단계다. 빠르기·박자표 찾기, 음표 길이 맞추기(양자화), 조표·임시표, 마디 나누기를 해야 한다. 리뷰에서 지적하는 문제도 대부분 여기서 나온다(아래 3). 도구는 music21(BSD), 화면 표시는 OpenSheetMusicDisplay(BSD) 또는 Verovio(LGPL), PDF는 MuseScore 프로그램(서버에서 따로 실행).

## 3. 경쟁 서비스와 품질 현실
| 서비스 | 형태·가격 | 메모 |
|---|---|---|
| Klangio (독일) | 앱별 Pro 월 $9.99, 전 앱 Universe 월 $24.99 (2025 앱스토어 기준) | 피아노·기타·보컬·드럼 앱 따로, 멀티 악기 Studio. **한국어 페이지 있음** |
| Songscription (미국) | 무료: 30초 무제한 + 3분 곡 월 10회. Pro: 15분 곡 월 100회 | 웹 편집기·MusicXML·Guitar Pro 내보내기. 풀밴드는 안 됨 |
| AnthemScore | 데스크톱 1회 구매 $19.97부터 | 피아노·악기곡에 강함 |
| Moises | 분리 + 코드·탭(앱 안에서만) | 악보 내보내기는 없음 |

- 품질 평가(MusicRadar): Klang.io는 "숙련된 사람 채보의 정확도에 한참 못 미친다". Songscription은 피아노는 "매우 정확"하지만 박자가 8분음표만큼 밀리고, 피아노가 아닌 곡은 "박자가 완전히 엉망". 제목 자체가 "진지한 채보는 당분간 사람이 한다"다.
- 2025 국제 채보 대회(AMT Challenge): 8팀 중 2팀만 기준 모델(MT3)을 넘었고, 여러 음이 겹치는 소리와 음색 변화는 여전히 어렵다고 결론.
- → **"AI 초안"으로 포지셔닝**하고, 받은 사람이 MuseScore(무료)에서 고칠 수 있게 MusicXML을 꼭 준다. 화면 안에 악보 편집기는 만들지 않는다.

## 4. 국내 수요와 대체재
- **사람 채보(크몽):** 멜로디 1단 분당 5천~2만 원, 피아노 2단 분당 1~3만 원, 베이스 채보 30마디 1만 원, AI 음원 멜로디+가사 4.5만 원. 3~4분 곡이면 보통 **2만~10만 원, 2~3일**.
- **악보 판매(악보바다·마피아니스트):** 유명한 곡은 사서 보면 된다. 그러면 Score가 필요 없다. Score가 필요한 곳은 **팔지 않는 악보**(신곡·인디·찬양곡, 베이스·드럼 파트 악보)다.
- **국내 AI 채보:** 드럼·베이스를 AI로 채보하는 국내 상용 서비스는 근거를 찾지 못했다(2024 커뮤니티 "상용화된 건 없는 것 같다"). 해외 도구는 한국어·원화 결제가 약하다.
- **누가 쓰나(가설):** 밴드 동호회·찬양팀의 베이스·드럼·건반 연주자(곡 카피), 피아노 반주자, 실용음악 입시생·학원. 지금 Sound를 쓰는 합창·성가대 사용자와도 겹친다.
- **확인 못 한 것:** 네이버 검색량(도구로 네이버 접근 불가). 대표가 네이버 광고 키워드 도구에서 "베이스 악보", "드럼 악보", "악보 추출", "채보" 검색량을 봐 주면 수요를 숫자로 확인할 수 있다.

## 5. 저작권
- 남의 곡을 악보로 옮기면 음악저작물을 **복제**한 것이 된다. 개인 연습용은 사적 이용 복제(저작권법 30조) 쪽으로 볼 여지가 있고, **나눠 주거나 팔면 배포**가 된다.
- 크몽 판매자 다수가 "저작권 있는 음원은 채보 안 함"이라고 써 둔 건, 그들이 남을 위해 악보를 만들어 **넘겨주기** 때문이다. 우리는 MR과 같은 구조다. 사용자가 자기 파일로 직접 만들고, 우리는 공개·공유하지 않는다. 그래서 같은 안내(개인 연습용, 배포 금지)로 갈 수 있다. **결제를 열기 전에 법무팀 확인을 받는다.**
- 모델 라이선스: Basic Pitch Apache 2.0(확인됨). Transkun MIT·YourMT3·ADTOF는 저장소의 LICENSE를 직접 확인해야 한다.

## 6. 수익성 (우리 상황 기준)
- **비용:** 채보 모델은 가볍다(Basic Pitch는 CPU로도 돈다). 대표 PC 워커로 충분하다. 곡당 원가는 사실상 0이고, 비용은 개발 시간이다.
- **가격 감:** 사람 채보 2만~10만 원, 해외 AI 월 1만~3만 원. 국내 AI 초안은 **곡당 2,000~5,000원**, 또는 Sound 유료 플랜에 포함하는 게 자연스럽다. 가격은 1월 결제 설계 때 정한다.
- **냉정한 판단:** 지금 병목은 기능이 아니라 **유입**이다(축가 작업 0건). Score도 사람이 와야 팔린다. 그래서 Score는 처음부터 **검색 유입을 데려오는 기능**으로 설계해야 의미가 있다. 예를 들어 "베이스 악보 추출" 검색 페이지 → Sound 업로드 → 악보 받기로 이어지게 한다. 그렇지 않으면 첫 매출을 앞당기지 못한다.

## 7. 권장 진행 순서
0. **메인 카테고리 정리(1일):** 첫 화면을 Ladida Lab 입구로 바꾸고 Sound / Score('준비 중') / Wedding 세 갈래로 나눈다. 지금 첫 화면 내용은 Sound로 옮긴다.
1. **버리는 실험(반나절~1일, 대표 승인 필요):** 테스트곡 2~3곡의 Sound 결과에서 베이스·피아노·보컬 트랙을 Basic Pitch(피아노는 Transkun과 비교)로 MIDI → 악보 PDF로 만든다. 대표가 원곡을 들으며 악보를 보고 판정한다: "고쳐 쓸 만한 초안인가?"
2. **판정 통과 시 MVP(1~2주):** Sound 결과 화면에 "악보 만들기" 버튼. 베이스·피아노·멜로디 중 고르기 → 웹에서 악보 보기 + PDF·MIDI·MusicXML 받기. "AI 초안" 표시. Beta 동안 무료.
3. **그다음 후보:** 코드 악보(찬양팀), 드럼 악보, 키를 바꾼 악보(Sound 키 조절과 연결), 베이스 탭.
4. **하지 않을 것:** 합창 4성부 악보, '그 밖' 트랙 악보, 화면 안 악보 편집기(MuseScore로 넘김), 생성 AI로 음표 채우기.

## 8. 위험
- **품질 실망 → 흥미 하락:** 실험 결과가 기대보다 거칠 수 있다(세계 최고 서비스도 박자가 무너진다). 그래서 실험을 먼저 하고, 기준은 "완벽한 악보"가 아니라 "고쳐 쓸 만한 초안"으로 둔다.
- **출시 지연:** Score를 만드는 동안 축가 유입 작업(대표 네이버 수집 요청·지인 공유·쇼츠 점검)은 멈추지 않는다.
- **범위 확장:** 악기를 다 하고 싶어지는 게 가장 큰 함정이다. 1차는 3종만 한다.

## 출처
- Klangio 가격: [App Store Piano2Notes](https://apps.apple.com/us/app/piano2notes/id1589420929), [Guitar2Tabs](https://apps.apple.com/app/id1589660528), [Sound On Sound: Transcription Studio](https://www.soundonsound.com/news/klangio-launch-transcription-studio), [Klangio 한국어](https://klang.io/ko/?p=18262)
- Songscription: [가격](https://songscription.ai/pricing), [MusicRadar 리뷰](https://www.musicradar.com/music-tech/humans-will-be-doing-all-the-serious-music-transcription-for-the-foreseeable-future-songscription-review), [MusicRadar Klang.io 리뷰](https://www.musicradar.com/music-tech/klang-io-promises-to-turn-audio-into-notated-transcriptions-lead-sheets-and-guitar-tabs-but-does-it-actually-work-klang-io-transcription-studio-review)
- AnthemScore 비교: [songscription 블로그(경쟁사 글)](https://www.songscription.ai/blog/best-music-transcription-software-2026)
- Moises: [Google Play](https://play.google.com/store/apps/details?id=ai.moises)
- 모델: [Basic Pitch](https://github.com/spotify/basic-pitch), [Transkun ONNX(MIT 표기)](https://huggingface.co/TuesdayCrowd/transkun-onnx), [Transkun 논문](https://www.arxiv.org/pdf/2404.09466), [YourMT3+](https://arxiv.org/html/2407.04822v3), [ADTOF](https://github.com/MZehren/ADTOF), [2025 AMT Challenge](https://arxiv.org/abs/2603.27528)
- 국내: [크몽 채보 1](https://kmong.com/gig/218651), [크몽 채보 2](https://kmong.com/gig/690087), [크몽 베이스](https://kmong.com/gig/173206), [AI 드럼 악보 시도기(gpters)](https://www.gpters.org/ai-image/post/airo-deureom-agbo-mandeulgi-reul-sidohaebogi?cs=oldest), [마피아니스트](https://www.mapianist.com/sheet/172257)
- 저작권: [찾기쉬운 생활법령 음악저작물](https://www.easylaw.go.kr/CSA/template/hwp/csm/705/2-1-1-3/parsed/content.view.html)

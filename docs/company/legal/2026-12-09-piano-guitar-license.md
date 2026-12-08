# Stem에 피아노·기타 트랙을 넣을 수 있는가: 사기, 다른 모델, 직접 학습

- 작성: 법무팀, 2026-12-09
- 요청: 기획실. 대표 질문은 "피아노/기타 라이선스 문제는 해결 안 되나? 구매한다던지 다른 모델 쓴다던지. 중요한 악기 요소인데."
- 성격: **법률 자문이 아니다.** 쟁점과 선택지를 정리한 것이고, 결정은 대표가 한다. 아래 '판단'은 모두 법무팀의 견해다.
- 조사 방법: LLM(Claude)이 공개 웹 문서(약관·가격표·저장소·데이터셋 페이지)를 읽고 정리했다. 웹 열람 도구는 긴 문장을 요약해서 돌려주는 경우가 있다. 그래서 따옴표 인용은 도구가 돌려준 원문 조각이다. 외부에 문의하거나 가입하지 않았다. 문의 문구는 초안만 두었다(7절).
- 함께 볼 문서: `docs/company/legal/2026-12-06-demucs-weights.md`, `docs/company/research/2026-12-06-separation-benchmark.md` 5절, `docs/company/research/2026-12-08-strings.md`, `docs/company/legal/2026-12-03-gaudio-api-terms.md`(외부 API를 쓸 때의 개인정보 쟁점), `engine/MODELS.md`

## 대표 결정 필요

1. **피아노·기타를 어떤 길로 갈지.** 법무팀 추천: **직접 학습(선택지 D)을 본선으로 둔다.** 현악과 같은 방식이다. 순서는 피아노 → 기타(전기·어쿠스틱을 묶은 한 트랙) → 전기·어쿠스틱 구분이다. 학습 데이터는 모두 CC0·퍼블릭 도메인·CC BY로 고른다. 비용은 0원이고 GPU 밤 시간만 든다. → 승인 / 다른 안
2. **외부 분리 API를 피아노·기타에 한해 쓸지.** 12-03 결정("Gaudio API는 쓰지 않는다. 우리 모델을 쓰고 발전시킨다")을 다시 여는 문제다. 법무팀 추천: **지금은 열지 않는다.** 이유는 세 가지다.
   - 약관상 "우리 사용자에게 결과를 재제공"하는 쓰임이 깨끗하게 허용된 곳은 Music.AI 하나다. 그런데 비용이 한 달 약 200~600달러다.
   - 가장 싼 MVSep은 기본 피아노·기타 모델이 라이선스가 불명인 BS-Roformer-SW다.
   - 어느 API를 쓰든 처리방침의 위탁·국외 이전 항목을 고쳐야 한다.
   - 대표가 "직접 학습 결과를 기다릴 수 없다"고 하면, Music.AI 종량제를 **유료 출시 뒤 한정 기능**으로 쓰는 안을 다시 검토한다. → 열지 않음 / Music.AI 검토 / MVSep 검토
3. **MVSep(ZFTurbo)에 가중치 라이선스 문의를 보낼지.** 초안은 7절에 있고, 보내는 사람은 대표다. 공개된 가중치 판매 제도는 찾지 못했다. 법무팀 추천: **보내도 손해는 없다.** 다만 답을 기다리느라 직접 학습을 늦추지는 않는다. → 보냄 / 보류
4. **SAM Audio(Meta) 시험 여부.** 피아노·기타를 글로 지정해 분리하는 모델이고, 가중치 라이선스가 로열티 없이 상업 사용을 막지 않는다. 그러나 **생성형(flow matching) 모델**이다. 그래서 반목표 A1("생성 모델로 채우지 않는다")의 정신과 부딪힌다. 법무팀은 이 원칙의 적용 범위(MR 복구만인지, Stem까지인지)를 정할 권한이 없다. → 시험해 본다(A1 투영을 붙여서) / 원칙상 제외

## 요약 (3줄)

1. **사는 길은 있다. 다만 "가중치 구매"는 공개된 길이 없고, 있는 것은 API(결과만 받기)다.** 피아노·전기기타·어쿠스틱기타를 따로 주는 API는 MVSep, AudioShake, Music.AI, LALAL.AI에 있다. 우리 사용자에게 결과를 넘기는 쓰임에 대해 약관이 막지 않는 곳은 MVSep(결과 상업 사용 명시)과 Music.AI(자기 제품 안에 넣는 것 허용)뿐이다. AudioShake와 LALAL.AI는 기본 약관이 막고 있어 별도 계약이 필요하다.
2. **상업 사용이 확인된 공개 피아노·기타 모델은 사실상 없다.** htdemucs_6s는 원저자가 "CC-NC-BY 가능성"이라고 했다. BS-Roformer-SW는 허락 사슬이 없다(2차 출처). Spleeter 5stems(피아노만, MIT)와 SAM Audio(Meta SAM License, 생성형)가 예외다.
3. **직접 학습용 상업 가능 데이터는 피아노는 넉넉하고 기타는 빠듯하다.** 피아노는 Musopen CC0·PD 실연과 Salamander 샘플(CC BY 3.0)이 있다. 전기기타는 Guitar-TECHS·EG-IPT·EGFxSet(모두 CC BY 4.0), 어쿠스틱은 GuitarSet(CC BY 4.0)이 있다. 반면 IDMT-SMT-Guitar(NC-ND), MAESTRO(NC-SA), SynthTab(NC)은 쓸 수 없다.

## 쟁점

1. 피아노·기타 분리 모델의 가중치를 사거나 허락받을 수 있는가.
2. 상업 분리 API의 결과를 우리 사용자에게 다시 제공해도 되는가. 비용은 얼마인가. 한국의 1인 개발자가 쓸 수 있는가.
3. 가중치 라이선스가 상업 허용으로 명시된 공개 피아노·기타 모델이 있는가. Meta에 htdemucs_6s 상업 사용을 물을 길이 있는가.
4. 직접 학습에 쓸 수 있는 피아노·기타 데이터의 라이선스는 무엇인가. SA·NC·ND 조항은 어떻게 걸리는가. 전기기타 데이터는 충분한가.
5. 외부 API를 쓰면 개인정보(위탁·국외 이전)와 우리 보관 정책은 어떻게 되는가.

## 근거

### 1. 사서 쓰는 길 (a): MVSep (ZFTurbo)

**피아노·기타 분리 종류** (API 문서 https://mvsep.com/en/full_api, 2026-12-09 열람)
- 피아노: "MVSep Piano (ID 29)". 모델 옵션은 "0 - mdx23c (2023.08, SDR: 4.79)" … "3 - SCNet Large (2024.09, SDR: 5.89)", "4 - Ensemble (SCNet + Mel, SDR: 6.20)", "5 - BS Roformer SW (SDR: 7.83) (default)"이다.
- 기타: "MVSep Guitar (ID 31)". 옵션은 "2 - mdx23c (2024.06, SDR: 6.34)", "3 - MelRoformer (2024.06, SDR: 7.02)", "5 - BSRoformer (viperx, SDR: 7.16)", "7 - BS Roformer SW (SDR: 9.05) (default)" 등이다.
- 전기·어쿠스틱 구분: "MVSep Acoustic Guitar (ID 66)", "MVSep Electric Guitar (ID 81)". 둘 다 옵션 "0 - Extract directly from mixture (default)" / "1 - Extract from guitar part"가 있다.
- 묶음: "BS Roformer Multi (ID 63)" (vocals, bass, drums, guitar, piano, other). 이 밖에 "MVSep Keys (106)", "Lead/Rhythm Guitar (101)"이 있다.
- **주의: 피아노·기타의 기본 모델이 BS Roformer SW다.** 우리가 12-06에 상업 후보에서 뺀 모델이다(5절).

**약관** (https://mvsep.com/terms, 2026-12-09 열람)
- 7절: "Processed outputs generated through the Service may be used commercially by You", "provided You possess the necessary rights to the original submitted content."
- 6절: "You retain ownership of uploaded content and generated outputs, subject to applicable third-party rights." 그리고 "The Operator does not claim ownership over uploaded content or generated outputs."
- 7절(모델 라이선스): "Some models are provided under licenses that permit non-commercial use only (for example, CC BY-NC 4.0)." 비상업 모델은 "available only through the website, not through the API, the mobile applications, batch processing or presets."
- 재판매나 다른 서비스에 넣는 것을 금지하는 조항은 **찾지 못했다.**
- 운영자: "Sole Proprietor (YTT) "Elmurodov Olimjon Ermat o'g'li"". 준거법은 "the laws of Uzbekistan", 관할은 우즈베키스탄 법원이다.
- 보증·면책(우리가 제3자 권리 주장을 받을 때 MVSep이 책임지는지): 열람 요약에 없었다 → **확인 못 함.**

**가격** (https://mvsep.com/plans, https://mvsep.com/credits)
- 크레딧 묶음(세금 포함)은 $30=2,000, $100=8,500, $500=50,000 등이고, "Standard models use 1 credit per minute of audio."
- 계수표에서 Piano(29), Guitar(31), Acoustic Guitar(66), Electric Guitar(81), BS Roformer Multi(63)는 모두 계수 1이다.
- "Final cost is calculated as: (base minutes + option minutes) × model multiplier × option multipliers", "Minimum charge is 1 credit per job."
- "Extract from guitar part" 옵션이 '옵션 분'을 더하는지는 **확인 못 함.**
- API 등급은 표에서 Registered "Limited", Premium "Full"이다. "non-Premium users can only request 1 concurrent job."

**가중치 구매(온프레미스 라이선스)**
- MVSep 사이트, 약관, ZFTurbo GitHub(https://github.com/ZFTurbo/Music-Source-Separation-Training/blob/main/docs/pretrained_models.md)에서 **가중치를 파는 제도나 상업 라이선스 안내를 찾지 못했다.**
- ZFTurbo 공개 사전학습 표에서 피아노·기타를 내는 모델은 HTDemucs4 6 stems 하나뿐이다. 가중치는 Meta 배포처 링크이고 라이선스 표기가 없다.
- 공개된 연락처는 환불 정책 페이지의 turbo@mvsep.com이다(검색 결과 요약, https://www.mvsep.com/refund-policy).

### 1. 사서 쓰는 길 (b): 그 밖의 상업 API

| 업체 | 피아노·기타 트랙 (1차 출처) | 가격 (1차 출처) | 우리 사용자에게 결과 재제공 (약관 원문) | 판정 |
|---|---|---|---|---|
| **AudioShake** | 모델 문서 https://developer.audioshake.ai/models.md : piano "Acoustic piano only.", keys(전자피아노·오르간 포함), guitar "All guitar-family parts together", guitar_electric "Electric guitar only (clean or distorted).", guitar_acoustic. 각 1.0 credit/min | 과금 문서 https://developer.audioshake.ai/billing.md : 원본 분 단위 × 대상 모델마다 과금, 올림. **크레딧 1개의 달러 가격은 공개 문서에 없음 → 확인 못 함** | 약관 https://www.audioshake.ai/terms 3.1: "solely for Customer's internal business purposes". 제3자에게 플랫폼을 "make … available" 금지, "for time sharing or service bureau purposes" 금지. 7.2: 경쟁 제품을 만들 목적의 접근 금지 | **기본 약관으로는 어렵다.** 우리처럼 일반 사용자에게 분리 결과를 주는 서비스는 'service bureau'로 읽힐 여지가 크다. 별도 계약(파트너 라이선스)이 필요하다고 본다 |
| **Music.AI** (Moises의 B2B) | 가격표 https://music.ai/pricing/ : "Stem separation - Guitar stems (Acoustic guitar, Electric guitar)", "Musical stems (Piano)", "(Keys)", "Guitar parts (Rhythm guitars, Solo guitars)" | 같은 곳. 종량제: 기타 묶음 "$0.1 / min", 피아노 "$0.07 / min". Professional "$25" 월(크레딧 $25 포함): 기타 $0.095, 피아노 $0.0665 | 약관 https://music.ai/terms/ 4(d): 라이선스는 "solely for your own internal business or individual purpose". 4(e)(iv): "allow third-parties to use or exploit the Service separate from your product(s) or services" 금지 → **우리 제품 안에서 쓰는 것은 전제로 보인다.** 8(c): "products and services that integrate with and rely on the Service"를 "Powered by Music.AI™"로 소개 가능(승인 필요). 다만 4(e)(iv)는 Service·Outputs를 "as the basis for developing a competitive solution"으로 쓰는 것도 금지한다. 4(e)(iii): Output으로 AI 학습 금지. 준거법은 유타주, 중재 | **가장 깨끗하다.** 남는 쟁점은 '경쟁 솔루션' 조항이 우리(분리 서비스)에 걸리는지다 → 문의나 변호사 확인. 결과로 우리 모델을 학습하는 것은 금지 |
| **LALAL.AI** (OmniSale GmbH) | API 문서 https://www.lalal.ai/api/help/ : piano, electric_guitar, acoustic_guitar (Andromeda·Perseus·Orion·Phoenix). 문서 스스로 "API v0 … deprecated"라고 적음 | 기업용 https://www.lalal.ai/business-solutions/ : "Custom Pricing". 소비자 묶음 가격은 2차 출처에만 있음 | 약관 https://www.lalal.ai/terms-and-conditions/ (2026-07-30 갱신): "resell or exploit for any commercial purposes"를 금지한다. 다만 **별도 계약으로 권리를 받으면 예외**라는 취지다(도구 요약). 기업용 페이지는 "Let your clients upload files and extract stems on your end."라고 적음 | **기업 계약이 필요하다.** 가격은 영업 문의 → 확인 못 함 |
| **Gaudio Lab** (참고, 12-03 결정으로 제외) | 가격표 https://www.gaudiolab.com/developers/resources/pricing : gsep_music_hq_v1이 전기기타·피아노를 분리 | "$0.0650 / min", 트랙마다 따로 과금 | 12-03 법무 문서 `2026-12-03-gaudio-api-terms.md` 참조 | 어쿠스틱 기타는 목록에 없다. 대표 결정으로 제외된 상태 |

- 한국 1인 개발자가 쓸 수 있는가
  - MVSep과 Music.AI는 셀프 가입·선불 크레딧 구조다. Music.AI 약관은 미국 금수국만 막는다(10(b)).
  - 한국 카드 결제가 되는지, 사업자 없이 기업 계약이 되는지는 **확인 못 함**(가입하지 않음).
  - AudioShake와 LALAL.AI의 기업 계약 최소 금액도 **확인 못 함.**
- 비용 추정(4절 표). 다음 가정을 쓴다.
  - Stem 요청이 하루 10곡 또는 30곡, 평균 4분이다. 한 달 1,200분 또는 3,600분이다.
  - 트랙은 피아노·전기기타·어쿠스틱기타 셋이다.

### 2. 다른 공개 모델

| 모델 | 트랙 | 가중치 라이선스 (1차 출처) | 판정 |
|---|---|---|---|
| **htdemucs_6s** (Meta) | + piano, guitar (전기·어쿠스틱 구분 없음) | 원저자 README https://github.com/adefossez/demucs : "The 6 source variant of htdemucs was trained only on Meta internal dataset, which likely means" / "CC-NC-BY license is applicable, as it was the case for all models released by FAIR." / "Do not write me to ask about it". 같은 README: "Note that the piano source is not working great at the moment." | **상업 불가로 취급.** 품질도 원저자가 피아노가 약하다고 적었다 |
| **BS-Roformer-SW** | + piano, guitar | 원저자 저장소에 라이선스 표기가 없다. 2차 출처 unblend 모델 카드 https://huggingface.co/Ryan5453/unblend : `bs_roformer_sw` "unlicensed", "No license grant exists anywhere in the chain." 같은 2차 출처들은 jarredou 원 계정이 삭제되었다고 적었다. "Apple Logic Pro에서 나왔다"는 말(12-06 unwa)은 이번에도 1차 근거를 **찾지 못했다** | **상업 불가로 취급.** MVSep API의 기본 피아노·기타 모델이라는 점이 1절 쟁점이 된다 |
| **Spleeter 5stems** (Deezer) | vocals / drums / bass / **piano** / other (기타 없음) | README https://github.com/deezer/spleeter : "The code of Spleeter is MIT-licensed". 가중치 MIT는 JOSS 논문 문장에 기댄다(12-06 문서와 같고, 이번에도 재확인 못 함). README는 LLM 에이전트에게 라이선스 문의를 하지 말라고 요청한다 | **피아노만 깨끗하다.** 품질은 낮다(12-06 연구소: 4stems 보컬 SDR 6.5~6.9). TensorFlow, Python 3.11 별도 환경이 필요하다 |
| **SAM Audio** (Meta, 2025-12) | 글·영상·구간으로 지정하는 "아무 소리" 분리. 악기 평가 항목 있음 | LICENSE https://raw.githubusercontent.com/facebookresearch/sam-audio/main/LICENSE ("SAM License", Last Updated: November 19, 2025): "non-exclusive, worldwide, non-transferable and royalty-free limited license" … "to use, reproduce, distribute, copy, create derivative works of, and make modifications to the SAM Materials." "SAM Materials"에는 "trained model weights"가 들어간다. 제한은 리버스 엔지니어링, 무역통제(군사 등), 법령 준수다. **NC 조항은 없다.** 다만 "Meta may modify this Agreement from time to time"이고 "All such changes will be effective immediately." HF 카드 https://huggingface.co/facebook/sam-audio-base 는 접근 신청(이름 등 정보 제공)이 필요하다 | **라이선스로는 이번 조사에서 가장 쓸 만한 공개 모델이다.** 그러나 논문 https://arxiv.org/abs/2512.18099 에 따르면 DAC-VAE 잠재공간에서 flow matching으로 소리를 **생성**하는 모델이다(검색 요약. PDF 본문은 직접 읽지 못함). 반목표 A1과 부딪힌다. 품질·GPU 메모리·속도는 **확인 못 함.** 학습 데이터도 공개 카드에 없다 |
| HF 커뮤니티 기타·피아노 RoFormer | - | 검색에서 Apache-2.0·MIT로 표기된 기타·피아노 전용 가중치를 **찾지 못했다.** MIT 표기 미러(예: AEmotionStudio)는 보컬·4트랙뿐이다 | 없음 |
| MVSep 자체 모델(mdx23c guitar 2024.06, SCNet piano 2024.09 등) | piano / guitar | 가중치를 공개하지 않는다(사이트 안에서만 씀) | 받을 수 없다. 7절 문의 대상 |

**Meta에 htdemucs_6s 상업 사용을 물을 길**
- facebookresearch/demucs 저장소는 2025-01-01에 보관되어 이슈를 열 수 없다(12-06 문서).
- 원저자는 "Do not write me to ask about it"이라고 적었다.
- 이번 검색에서도 Meta FAIR 모델의 상업 라이선스 신청 창구는 **찾지 못했다.**
- SAM 계열은 별도 라이선스 문서가 있어 신청 없이 쓰는 구조다.
- → 법무팀 판단: htdemucs_6s는 물을 곳이 없다고 보는 편이 현실적이다.

### 3. 직접 학습 데이터

| 데이터 | 내용 | 라이선스 (1차 출처) | 학습 가능? |
|---|---|---|---|
| **Musopen Complete Chopin** archive.org `musopen-chopin` https://archive.org/details/musopen-chopin | 쇼팽 피아노 실연. Apple Lossless 82개 약 2.9GB | "CC0 1.0 Universal" | **가능.** 현악 연구(12-08)에서 이미 받음 |
| Musopen Kickstarter 슈베르트 소나타, Goldberg | 피아노 실연(슈베르트 3.3시간) | Public Domain Mark / CC0 (12-08 연구소가 archive.org 원문 확인) | **가능** |
| **Salamander Grand Piano** https://github.com/sfzinstruments/SalamanderGrandPiano | 야마하 C5 샘플. MIDI를 렌더링하면 '피아노 정답'을 무한정 만들 수 있다 | "Creative Commons Attribution 3.0 Unported" (저장소 문구, 검색 요약) | **가능**(출처 표기) |
| **Slakh2100** https://zenodo.org/records/4599666 | MIDI 합성 2,100곡, 145시간. 모든 곡에 Piano·Guitar·Drums·Bass가 있다 | "Creative Commons Attribution 4.0 International" | **가능.** 다만 합성 소리라 실제 곡과 차이가 있다(12-08 현악 교훈). 렌더에 쓴 샘플 라이브러리 이름은 페이지에 없다 → 그 약관이 학습을 허락하는지 **확인 못 함** |
| **GuitarSet** https://zenodo.org/records/3371780 | **어쿠스틱** 기타 실연, 헥사포닉 픽업(줄마다 따로 녹음) | "Creative Commons Attribution 4.0 International" | **가능.** 분량은 페이지에 없다. 논문상 약 3시간으로 알려져 있으나 이번에 재확인 못 함 |
| **Guitar-TECHS** https://zenodo.org/records/14963133 | **전기**기타. 3명의 전문 연주자, 기법·곡 발췌·코드·스케일. "Direct input (DI)" 신호와 "Amplifier microphone" 신호 포함, 4.1GB | "Creative Commons Attribution 4.0 International" | **가능.** 총 길이는 페이지에 없다("over five hours"는 검색 요약 = 2차). DI가 있어 앰프 시뮬레이션으로 음색을 늘릴 수 있다 |
| **EG-IPT** https://zenodo.org/records/15205644 | 전기기타(Gibson SG) 연주 기법 19종, 단음 52,320개, "28 hours, 22 minutes, and 56 seconds" | "Creative Commons Attribution 4.0 International" | **가능.** 단음이라 '곡 모양' 재료로는 약하다. 혼동 상대나 증강용으로 쓴다 |
| **EGFxSet** https://zenodo.org/records/7044411 | 스트랫 22프렛 전 음, 픽업 5종 × 이펙트 12종, 5.8GB | "Creative Commons Attribution 4.0 International" | **가능.** 단음 위주(이번에 확인 못 함). 왜곡·모듈레이션 음색 다양화에 쓴다 |
| EGDB (Chen et al., ICASSP 2022) https://ss12f32v.github.io/Guitar-Transcription/ | 전기기타 240곡(약 1.5시간), DI + 앰프 3종 렌더 | 원 페이지에 라이선스 표기 **없음.** 파생 렌더(Zenodo 12674910)는 CC BY 4.0이지만 원재료 권리가 불명 | **쓰지 않음**(URMP 때와 같은 이유) |
| IDMT-SMT-Guitar https://zenodo.org/records/7544110 | 전기·어쿠스틱 기타 단음·리프 | "Creative Commons Attribution Non Commercial No Derivatives 4.0 International" | **불가**(NC, ND) |
| MAESTRO https://magenta.withgoogle.com/datasets/maestro | 피아노 실연 198.7시간 | "Creative Commons Attribution Non-Commercial Share-Alike 4.0" | **불가**(NC). 평가에만 쓸지는 변호사 확인 항목 |
| SynthTab https://raw.githubusercontent.com/yongyizang/SynthTab/main/README.md | 탭 기반 합성 기타 | "CC BY-NC 4.0" (README, 검색 요약) | **불가** |
| MUSDB18, MoisesDB, MedleyDB | 일반 다트랙 | 비상업(12-06·12-08 문서) | **불가** |

**CC 조항이 학습에 걸리는 방식** (Creative Commons 공식 안내 https://creativecommons.org/using-cc-licensed-works-for-ai-training-2/)
- "CC licenses apply only when copyright permission is required."
- BY·SA·ND는 "are triggered only when works or adaptations of works are publicly shared."
- NC는 "applies to all uses requiring permission under copyright." → **NC 데이터는 학습에도 걸린다고 보는 편이 안전하다.**
- ND는 "would require that ND-licensed content not be used as training data."
- SA는 "If AI models or outputs are based on ShareAlike content and they will be shared publicly, following the ShareAlike condition would require AI developers to use the same CC license". 우리는 가중치를 공개하지 않는다. 그래도 '결과물 공개'가 SA를 부르는지는 열려 있다 → 이번 추천 목록에서는 SA 데이터를 아예 뺐다.
- 출처 표기: "attribution could be a simple link to the source of the dataset used to train the model." → `/copyright` 페이지에 데이터셋 링크 목록을 두면 된다.

**전기기타 데이터가 충분한가 (법무팀 추정, 연구소 확인 필요)**
- 상업 가능한 **실제 곡 모양** 전기기타는 Guitar-TECHS(3명, 몇 시간)가 거의 전부다. 여기에 단음 묶음(EG-IPT 28시간, EGFxSet)과 합성(Slakh 기타)을 더할 수 있다.
- 피아노(실연 수십 시간 + 샘플 렌더 무한)보다 **확실히 빠듯하다.**
- 현악 연구에서는 4중주 실연 4.1시간 + 합성으로 실연 시험 SDR 13dB까지 갔다. 기타는 다음 두 가지가 더 어렵다고 본다(추정).
  - 음색 폭이 넓다(클린부터 디스토션까지, 앰프·이펙트).
  - 피아노·신스와 대역이 겹친다.
- DI 신호에 앰프 시뮬레이션을 걸어 음색을 늘리는 방법이 핵심일 것이다. 앰프 시뮬레이터나 캡처 파일의 라이선스가 '학습용 렌더'를 허락하는지는 도구마다 확인해야 한다(이번에 조사 안 함).
- **전기·어쿠스틱 구분은 어쿠스틱 실연(GuitarSet)이 한 데이터셋뿐이라 가장 늦게 가능하다**고 본다.

### 4. 우리 쪽 문서
- 12-03 결정(`decisions.md`): "Gaudio API는 쓰지 않는다. 우리 모델을 쓰고 발전시키며, Gaudio는 비교 기준·연구 양분으로만 쓴다." 문언은 Gaudio에 대한 것이다. 그러나 취지는 '외부 API에 기대지 않는다'로 읽힌다 → 외부 API 선택지는 대표가 이 원칙을 다시 열어야 한다.
- 개인정보: 외부 API를 쓰면 사용자 음원(우리 복구 MR)이 그 업체로 간다. 12-03 `gaudio-api-terms.md`와 `beta-docs.md`에서 정리한 대로 개인정보보호법 제28조의8(국외 이전)·처리방침 7항(위탁)·8항(국외 이전)을 고쳐야 한다. 업체별 보관 기간이 우리 "24시간 뒤 삭제"와 맞는지도 확인해야 한다(MVSep·Music.AI·AudioShake의 보관 기간은 이번에 **확인 못 함**).
  - MVSep은 우즈베키스탄 개인사업자, Music.AI는 미국(유타), AudioShake는 미국(캘리포니아), LALAL.AI는 OmniSale GmbH다(국가 표기는 약관 열람 요약에 없음).

## 우리 제품에 대한 의미

- **"구매"로 깨끗하게 끝나는 길은 지금 공개된 것이 없다.** 돈을 내고 살 수 있는 것은 'API 결과'다. 그마저 우리처럼 일반 사용자에게 분리 결과를 파는 서비스는 업체 입장에서 경쟁자다. 그래서 약관이 막거나(AudioShake·LALAL.AI) 애매한 조항(Music.AI '경쟁 솔루션')이 붙는다.
- **MVSep은 싸고 약관도 느슨하지만, 우리가 피하려던 위험을 그대로 들여온다.** 기본 피아노·기타 모델이 BS-Roformer-SW다. MVSep은 "비상업 모델은 API에 안 낸다"고 적었지만, SW는 'NC'가 아니라 '허락 사슬 불명'이다. 이 차이는 약관이 다루지 않는다.
  - API 옵션으로 SW가 아닌 MVSep 자체 모델(SCNet piano, mdx23c guitar 등)을 고를 수는 있다. 그 모델들의 학습 데이터도 공개되지 않았다.
  - 운영자가 개인사업자이고 준거법이 우즈베키스탄이라, 분쟁이나 서비스 중단에 대응하기 어렵다.
- **Music.AI가 약관상 가장 깨끗하지만 비싸다.** 곡당 4분 기준 약 0.68달러(피아노+기타 묶음)다. 우리 유료 가격이 정해지기 전이라, 무료 Beta에서 주면 그대로 비용이 된다.
- **직접 학습은 현악에서 이미 해 본 길이다.**
  - 피아노는 데이터가 현악보다 오히려 많다(CC0 실연 + 샘플 렌더).
  - 기타는 데이터가 빠듯하다. 그래서 '한 트랙 기타'부터 시작하고 전기·어쿠스틱 구분은 뒤로 미루는 것이 현실적이다.
  - 결과 가중치는 우리 소유다(출발점 Kim MIT + CC0/PD/CC BY 데이터). Stem 4트랙을 유료로 팔 때도 걸림이 가장 적다.
- **SAM Audio는 라이선스만 보면 반가운 후보다.** 그러나 생성형이라는 점이 회사 원칙(A1)과 부딪힌다. Meta가 약관을 일방적으로 바꿀 수 있다는 점도 위험이다. 원칙 적용 범위는 대표가 정할 몫이다.

## 선택지

비용은 한 달 기준이다. 가정: Stem 요청 하루 10곡 / 30곡, 평균 4분(1,200분 / 3,600분). 피아노·전기기타·어쿠스틱기타 세 트랙. 품질 예상은 법무팀이 아니라 연구 쪽 감이며, 청취 전에는 모른다.

| 선택지 | 내용 | 법적 위험 | 월 비용 (10곡/일 → 30곡/일) | 시간 | 품질 예상 |
|---|---|---|---|---|---|
| A. MVSep API | Piano·Electric·Acoustic Guitar 3회 호출 (또는 BS Roformer Multi 1회로 피아노+기타) | **중간~높음.** 결과 상업 사용은 약관에 명시. 그러나 기본 모델이 SW(허락 사슬 불명). 보증·면책 확인 못 함. 우즈베키스탄 준거법. 국외 이전 고지 필요 | 3회: 3,600~10,800 크레딧 ≈ **$42~127** ($100 묶음 기준 $0.0118/크레딧). Multi 1회: ≈ $14~42 | 연동 1~2일 | 높음(업계 상위. 피아노 SDR 7.8, 기타 9.1은 MVSep 자체 수치) |
| B. Music.AI API | 피아노 + 기타 묶음(전기·어쿠스틱) | **낮음~중간.** 자기 제품 안 사용을 전제로 한 약관. '경쟁 솔루션' 조항 해석이 남음. 결과로 학습 금지. 국외 이전 고지 필요 | 종량제 $0.17/분 → **$204~612** (Professional $25/월이면 $0.1615/분 → $194~581) | 연동 1~2일 | 높음으로 추정(Moises 계열). 직접 들어 보지 않음 |
| C. AudioShake / LALAL.AI 기업 계약 | 영업 문의 후 계약 | 계약서에 따라 낮아질 수 있음. 기본 약관으로는 불가 | **확인 못 함**(크레딧 단가·기업가 비공개) | 협상 수 주 | 높음으로 추정 |
| **D. 직접 학습** (추천) | 현악 str5와 같은 방식. Kim(MIT)에서 출발해 피아노 → 기타(한 트랙) → 전기·어쿠스틱 구분 순서. 데이터는 CC0/PD/CC BY만 | **낮음.** 가중치가 우리 것이고 데이터 허락이 문서로 남는다. CC BY 출처 표기 의무(링크 목록)만 남음 | **0원**(전기료 제외). 데이터 수 GB | 피아노 하룻밤~이틀, 기타 2~4일 + 청취. 전기·어쿠스틱 구분은 그 뒤 | 피아노는 쓸 만할 가능성이 높음. 기타는 불확실(데이터 빠듯). 현악처럼 업계 모델보다 일부 구간에서 덜 뽑을 수 있음 |
| E. SAM Audio | 텍스트 "piano", "electric guitar"로 분리, 결과에 A1 투영 | **낮음~중간.** 로열티 없는 허락, NC 없음. Meta 일방 변경 가능. 학습 데이터 불명 | 0원 | 시험 1~2일(어댑터, GPU 메모리 미확인) | 모름. 생성형이라 원곡에 없는 소리가 섞일 수 있음 |
| F. Spleeter 5stems (피아노만) | 피아노만 추가 | **낮음**(MIT. 가중치 근거는 JOSS 논문) | 0원 | 별도 Python 3.11 환경 + 어댑터 2~3일 | 낮음(오래된 모델) |
| G. htdemucs_6s 또는 SW를 Beta에서만 | 12-06 Demucs 선택지 B와 같은 구조 | **높음.** 6s는 원저자가 NC 가능성을 직접 언급했다. 결제 직전 회사의 Beta는 비상업이라 단정하기 어렵다 | 0원 | 1일 | 6s 피아노는 원저자도 약하다고 함. SW는 높음 |
| H. 보류 | 4트랙 유지 | 없음 | 0원 | - | - |

## 법무팀 추천

**D(직접 학습)를 본선으로 하고, 피아노부터 시작한다.**

1. 데이터는 표 3절의 '가능' 항목만 쓴다.
   - 피아노: Musopen CC0/PD, Salamander CC BY 3.0, Slakh CC BY.
   - 기타: Guitar-TECHS, EG-IPT, EGFxSet, GuitarSet(모두 CC BY 4.0), Slakh 기타.
   - NC·ND·SA, 그리고 라이선스가 표기되지 않은 데이터(EGDB, URMP 등)는 학습에 넣지 않는다.
   - 받을 때마다 Zenodo/archive.org 페이지의 라이선스 줄과 날짜를 `engine/MODELS.md`나 연구 문서에 박제한다(12-08 현악 방식 그대로).
2. 출시할 때 `/copyright`에 학습 데이터셋 링크와 저작자 표기를 둔다(CC 공식 안내 수준).
3. 기타는 '기타 한 트랙'까지만 목표로 잡는다. 전기·어쿠스틱 구분은 어쿠스틱 실연 데이터가 하나(GuitarSet)뿐이라 뒤로 미룬다.
4. 병행: MVSep에 가중치 라이선스 문의를 보낸다(7절 초안, 보내는 것은 대표). 답이 와도 SW 계열은 받지 않는다. MVSep 자체 학습 모델의 데이터 출처를 확인받는 것이 조건이다.
5. 외부 API(A·B·C)는 지금 열지 않는다. 직접 학습한 기타가 청취에서 떨어지고 대표가 "기타는 꼭 있어야 한다"고 하면, 그때 **B(Music.AI)를 유료 기능 한정으로** 다시 검토한다. 그 경우 처리방침 위탁·국외 이전 수정이 먼저다.
6. G(6s·SW를 Beta에서)는 추천하지 않는다. 4트랙 htdemucs보다 근거가 나쁘다(원저자가 NC 가능성을 직접 말함).

## 전문가(변호사) 확인이 필요한 지점

1. **MVSep 결과의 권리 사슬.** MVSep 약관이 "결과 상업 사용 가능"이라고 해도, MVSep이 쓴 모델(BS-Roformer-SW)에 허락이 없다면 그 결과를 쓰는 우리에게 위험이 남는가(한국·미국). 우즈베키스탄 준거법 약관의 실효성.
2. **Music.AI 약관 4(e)(iv)의 "competitive solution"이** 분리 결과를 일반 사용자에게 파는 우리 서비스에 걸리는가. 8(c) "Powered by Music.AI" 표기가 의무인가.
3. **AudioShake 약관 3.1의 "service bureau" 금지가** API로 받은 결과를 우리 사용자에게 주는 경우까지 막는가(별도 계약 필요 여부).
4. **CC BY 데이터로 학습한 가중치를 공개하지 않고 서버에서만 쓰는 경우,** BY 출처 표기 의무가 생기는가. 생긴다면 어느 수준인가(한국 저작권법상 학습의 이용 형태 포함).
5. **SA 데이터(The Spheres, SynthSOD 등)를 학습에 쓰고 결과 오디오만 공개하는 경우** SA 조항이 미치는가. 이번 추천에서는 빼 두었지만, 기타·현악 데이터 확장 때 다시 나온다.
6. **NC 데이터(MAESTRO, PHENICX 등)를 '평가에만' 쓰는 것이** 상업 회사의 연구 활동으로서 NC에 걸리는가. CC 안내는 NC가 "all uses requiring permission"에 적용된다고 한다.
7. **SAM License의 "Meta may modify … effective immediately"** 조항이 이미 받은 가중치의 계속 사용에 미치는 영향.
8. 외부 API 사용 시 개인정보보호법 제28조의8 고지로 충분한지, 아니면 우즈베키스탄처럼 적정성 인정이 없는 나라로의 이전에 추가 요건이 있는지.

## 7. 문의 초안 (보내지 않음. 보내는 것은 대표)

**MVSep(ZFTurbo)용.** 보내는 곳은 turbo@mvsep.com(환불 정책 페이지에 있는 연락처, 검색 요약 기준)이다. 사이트의 "Contact support"도 있다.

```
Subject: Licensing inquiry: piano / guitar separation weights for a small hosted web service (Ladida Lab)

Hi ZFTurbo / MVSEP team,

Thank you for MVSEP and for your open-source training code.

I run Ladida Lab (https://ladidalab.com), a one-person web tool that makes backing tracks
from songs with choirs (church choirs, musicals, worship). We are a free beta today and plan
to start small paid plans in the coming months. We would like to add piano and guitar tracks
(ideally electric / acoustic separately) to our stem feature.

Two questions:

1. On-premise weights: Do you license any of your own piano or guitar models
   (for example SCNet Large piano 2024.09, mdx23c / MelRoformer guitar 2024.06,
   electric / acoustic guitar models) for server-side inference on our own GPU?
   The weights would never be redistributed. If so, what are the terms and price,
   and can you tell us what data the models were trained on?

2. API: If we use the MVSEP API instead and return the separated piano / guitar tracks
   to our own users inside our product, is that allowed under your Terms (section 7)?
   Which piano / guitar model options are cleared for this use? We noticed the default
   piano and guitar models are BS Roformer SW; can you confirm its license status?

We are happy to credit MVSEP on our site.

Thank you,
<대표 이름>
Ladida Lab — hello@ladidalab.com
```

- Music.AI용(B를 검토하게 될 때만): 질문은 두 가지다. ① 약관 4(e)(iv) "competitive solution"이 분리 결과를 일반 사용자에게 유료로 제공하는 우리 서비스에 걸리는가. ② 업로드 음원 보관 기간과 처리 지역. 문구는 필요할 때 만든다.

## 확인 못 한 것 (모음)

- MVSep 약관의 보증·면책 조항, 업로드 음원 보관 기간, "Extract from guitar part" 옵션의 추가 크레딧.
- MVSep의 가중치 판매 여부(공개 안내 없음).
- AudioShake 크레딧 1개의 달러 가격과 파트너 계약 조건. LALAL.AI 기업 가격.
- 각 API의 한국 카드 결제 가능 여부, 사업자 없이 계약할 수 있는지.
- BS-Roformer-SW가 Apple Logic Pro에서 나왔다는 말의 1차 근거(이번에도 못 찾음). 원저자 계정 삭제는 2차 출처.
- SAM Audio의 학습 데이터, 피아노·기타 품질, RTX 3060에서의 메모리·속도. 논문 본문 직접 열람.
- Spleeter 가중치 MIT의 1차 문장(JOSS 논문) 재확인.
- GuitarSet, Guitar-TECHS의 총 길이(페이지에 없음). EGDB 원본 라이선스.
- Slakh2100 렌더에 쓴 샘플 라이브러리의 약관이 학습을 허락하는지.
- 앰프 시뮬레이터·캡처 파일을 학습용 렌더에 써도 되는지.

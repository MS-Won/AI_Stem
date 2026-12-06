# Demucs v4 `htdemucs` 가중치를 악기 분리(Stem) v1에 써도 되는가

- 작성: 법무팀, 2026-12-06
- 요청: 기획실. Stem v1 설계(`docs/superpowers/specs/2026-12-06-stem-v1-design.md`)는 "Beta에는 htdemucs로 먼저 내고 정식 유료 전에 결론"으로 되어 있다. 그 결론을 낼 근거를 모은다.
- 성격: 법률 자문이 아니다. 쟁점과 선택지를 정리한 것이고, 결정은 대표가 한다.
- 함께 볼 문서: `engine/MODELS.md`, `docs/company/research/2026-12-03-licensed-models.md`(연구소), `docs/company/legal/2026-12-03-model-training-data.md`(법무팀, 학습 데이터 일반론·한국법).
- 조사 방법 고지: 이 문서는 LLM(Claude)이 공개 저장소와 웹 문서를 읽고 정리했다. Spleeter 저장소가 LLM 사용 시 밝혀 달라고 요청하고 있어서 적어 둔다. 원저자·Meta에는 문의하지 않았다(Demucs 원저자가 "문의하지 말라"고 적었고, Spleeter도 에이전트의 문의를 원하지 않는다).

## 대표 결정 필요

1. **유료 서비스에서 htdemucs를 쓸지.** 법무팀 추천: **쓰지 않는다.** 원저자가 "가중치에 라이선스를 줄 수 없다"고 적었고, Hugging Face 가중치 카드의 MIT 표기도 원저자가 2026-08-31에 직접 지웠다. → 승인 / 수정
2. **무료 Beta에서 htdemucs로 Stem v1을 먼저 낼지.** 법무팀 추천: **조건부 허용(선택지 B).** 조건은 ① Stem 기능을 결제·크레딧과 묶지 않는다, ② 결제를 여는 날 전까지 대체 모델로 바꾼다(교체 기한을 날짜로 박는다), ③ 지금부터 대체 후보 청취 실험을 병행한다. 단, 로드맵상 **결제가 Stem보다 먼저 열리면 'Beta 전용 기간'이 사실상 없다.** 그 경우에는 처음부터 대체 모델로 내는 편(선택지 C)이 낫다. → B / C / 다른 안
3. **대체 4트랙 모델 청취 실험을 연구소에 맡길지.** 후보: Spleeter 4stems(MIT, Deezer 자체 데이터, 품질 낮음), Huge-SCNet-4stems·bs_roformer_4stems_ft(Apache-2.0 표기, 학습 데이터·계보 불명). 비용 0원, GPU 시간만 든다. → 맡김 / 보류

## 요약 (3줄)

1. htdemucs의 **코드는 MIT가 분명하지만, 가중치는 허락 자체가 확인되지 않는다.** 원저자(Défossez)는 "가중치 라이선스는 분명하지 않다 … 라이선스를 줄 수 없다 … 문의하지 말라"고 적었고, Meta 공식 답변은 찾지 못했다. HF 가중치 카드의 MIT 표기는 2026-08-31 원저자 커밋으로 삭제됐다.
2. 학습 데이터 중 MUSDB18은 배포처가 "학술 목적으로만" 쓸 수 있다고 하고, 나머지 800곡은 출처·권리가 공개되지 않은 Meta 내부 데이터다. 유료 판매·대행 사이트(fal.ai, Replicate 등)가 Demucs를 돌리는 사례는 있지만, 허락을 받았다는 근거는 아니다.
3. 법무팀 견해: (가) 무료 Beta는 위험이 낮다고 보지만 "비상업"이라고 단정하기 어렵고, 결제 직전 회사의 Beta는 상업 목적으로 볼 여지가 있다. (나) 유료 전환 후 사용은 **추천하지 않는다.** 대체는 Spleeter 4stems(가장 깨끗, 품질 낮음)와 Apache 표기 커뮤니티 모델(품질 기대, 계보 불명) 중 청취로 고른다.

## 쟁점

1. htdemucs 가중치에 사용 허락(라이선스)이 있는가. 코드의 MIT가 가중치까지 덮는가.
2. 학습 데이터(MUSDB18HQ + 내부 800곡)의 이용 제한이 가중치의 상업 이용에 영향을 주는가.
3. 남들이 상업적으로 쓰고 있다는 사실이 우리에게 근거가 되는가.
4. 무료 Beta는 "비상업"인가.
5. 대체할 수 있는 4트랙(드럼·베이스·그 밖·보컬) 모델과 그 라이선스.

## 근거

### 1. Demucs 저장소와 가중치 (2026-12-06 확인)

**facebookresearch/demucs (Meta 원 저장소)** https://github.com/facebookresearch/demucs
- 보관 상태: "This repository was archived by the owner on Jan 1, 2025. It is now read-only."
- README: "As I am no longer working at Meta, this repository is not maintained anymore."
- License 절: "Demucs is released under the MIT license as found in the LICENSE file." 가중치에 대한 별도 문구는 **없다**.
- 모델 설명: "htdemucs: first version of Hybrid Transformer Demucs. Trained on MusDB + 800 songs. Default model." / "htdemucs_ft … Same training set as htdemucs."
- LICENSE 원문 https://raw.githubusercontent.com/facebookresearch/demucs/main/LICENSE: "MIT License / Copyright (c) Meta Platforms, Inc. and affiliates. / Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software") …" → 대상은 "software and associated documentation files"다. 가중치 파일이 여기에 들어가는지는 문언상 분명하지 않다.
- 가중치 배포처: 저장소의 `demucs/remote/files.txt`에 `hybrid_transformer/955717e8-8726e21a.th` 등 파일 이름만 있고, 실제 파일은 `dl.fbaipublicfiles.com/demucs/...`에서 받는다. 배포처에서 라이선스 문구·헤더는 **확인 못 함**(파일이 커서 열람 도구가 내용을 읽지 못함). 배포처 디렉터리에 라이선스 파일이 있다는 근거도 찾지 못했다.

**adefossez/demucs (원저자가 Meta를 떠난 뒤 관리하는 공식 저장소)** https://github.com/adefossez/demucs
- "This is the officially maintained Demucs now that I (Alexandre Défossez) have left Meta to join Kyutai."
- License 절 원문:
  > "Demucs code is released under the MIT license as found in the LICENSE file.
  > The license of the weights is not clear: MusDB contains some data that were only usable for research purpose.
  > I sadly cannot help granting a license, both coming from Meta custom data, or from the original MusDB data.
  > The 6 source variant of htdemucs was trained only on Meta internal dataset, which likely means
  > CC-NC-BY license is applicable, as it was the case for all models released by FAIR.
  > Do not write me to ask about it, I won't be able to clarify the situation further,
  > either for MusDB or Meta internal dataset."
- 읽는 법(법무팀 해석): 4트랙 htdemucs에 대해 원저자는 "불분명"이라고만 했다. "비상업(CC BY-NC)일 것 같다"는 말은 6트랙 변형(`htdemucs_6s`)에 대한 것이다. 다만 4트랙도 MUSDB(연구용)와 Meta 내부 데이터를 같이 썼으므로 더 나은 상태라고 볼 근거는 없다.

**Hugging Face 가중치 카드 (원저자 계정)** https://huggingface.co/adefossez/HTDemucs
- 카드 본문: "Weights for the htdemucs pretrained model of Demucs, music source separation in the waveform domain."
- 현재 메타데이터(HF API https://huggingface.co/api/models/adefossez/HTDemucs): `tags: ["audio","music","music-source-separation","demucs","region:us"]`, **license 필드 없음**. createdAt 2026-07-11, lastModified 2026-08-31.
- 커밋 기록 https://huggingface.co/adefossez/HTDemucs/commits/main : 마지막 커밋 "Remove license from model card"(cbc8a9b, 작성자 adefossez, 8월 31일). 변경은 README.md 한 줄 삭제.
- 삭제 전 판(bf35a81)의 카드는 열람 도구 요약상 **MIT로 표기**되어 있었다. 원문 줄을 그대로 뽑지는 못했다(도구가 원문 인용을 거절, 요약만 받음) → "MIT 표기가 있었다가 원저자가 지웠다"는 것은 커밋 메시지와 요약에 근거한 것이고, 지워진 줄의 정확한 문구는 **확인 못 함**.
- 같은 저장소 토론 https://huggingface.co/adefossez/HTDemucs/discussions/1 "Is the `license: mit` on these weights intentional?": 유료 도구에서 htdemucs를 쓰는 사람이 "MIT 표기가 의도된 것인지, 아니면 연구 전용 입장이 그대로인지" 물었고, 이후 6명이 상업 이용 가능 여부를 거듭 물었다. **원저자·관리자 답변은 없다.** 그 사이 원저자는 답 대신 MIT 표기를 지웠다(시간 순서상).

**논문** Rouard, Massa, Défossez, "Hybrid Transformers for Music Source Separation" https://arxiv.org/abs/2211.08553
- "we leverage an internal dataset composed of 800 songs on top of the MUSDB dataset"
- "We curated an internal dataset composed of 3500 songs with the stems from 200 artists with diverse music genres." → 필터링으로 800곡 선택.
- "We release the training code, pre-trained models, and samples on our github facebookresearch/demucs." 라이선스 문구는 없다. 내부 데이터의 출처·이용 조건은 **공개되지 않았다**.
- 별도의 모델 카드(용도·제한을 적은 문서)는 **찾지 못했다**.

**Meta 공식 답변**
- facebookresearch/demucs 이슈, Meta AI 공식 페이지에서 htdemucs 가중치의 상업 이용에 대한 Meta 측 답변은 **찾지 못했다**. 저장소가 보관되어 새 이슈도 열 수 없다.
- 참고(다른 제품): Meta의 AudioCraft(MusicGen) 가중치는 CC BY-NC로 명시돼 있다는 이슈가 있다(https://github.com/facebookresearch/audiocraft/issues/198, 검색 결과 요약으로만 봄, 원문 미확인). Demucs 조건이 아니므로 근거로 쓰지 않는다. 원저자가 말한 "FAIR가 낸 모델은 모두 CC-NC-BY였다"와 같은 방향이라는 정도만 참고한다.

### 2. 학습 데이터 MUSDB18 (2026-12-06 확인)

https://sigsep.github.io/datasets/musdb.html
- 접근은 신청제이고 "the tracks can only be used for academic purposes."
- 구성: DSD100 100곡(원 자료 Mixing Secrets의 권리 안내를 따르라고만 함), MedleyDB 46곡 "licensed under Creative Commons (BY-NC-SA 4.0)", The Easton Ellises 2곡 "(BY-NC-SA 3.0)", Native Instruments 2곡(라이선스 문구 없음).
- **학습한 모델이나 그 출력의 이용에 대해서는 아무 말도 없다.**

**CC BY-NC 4.0의 '비상업' 정의** https://creativecommons.org/licenses/by-nc/4.0/legalcode.en (1조 9호)
- "NonCommercial means not primarily intended for or directed towards commercial advantage or monetary compensation."

**학습 데이터 → 가중치 상업 이용 영향에 대한 공식 견해**
- 이 질문에 답한 정부·법원·데이터셋 관리자(sigsep)·Meta의 공식 견해는 **찾지 못했다**.
- 가장 가까운 1차 견해는 원저자 본인의 것이다: MUSDB의 연구용 제한과 Meta 내부 데이터 때문에 "라이선스를 줄 수 없다". 즉 **가중치를 만든 사람이 데이터 제한이 가중치에 영향을 준다고 보고 있다.**
- 한국법상 "이미 학습된 모델을 쓰기만 하는 쪽"의 책임은 법무팀 12-03 문서(`2026-12-03-model-training-data.md` 2절)에서 정리했고, 한국 판결·정부 안내는 그때도 찾지 못했다. 이번에 새로 찾은 것은 없다.

### 3. 상업 서비스에서 Demucs를 쓰는 사례

| 사례 | 1차 출처 | 확인한 내용 | 라이선스 언급 |
|---|---|---|---|
| fal.ai Demucs API | https://fal.ai/models/fal-ai/demucs/llms.txt | "$0.0007 per seconds". 모델 선택지 "htdemucs", "htdemucs_ft", "htdemucs_6s" … 기본값 htdemucs_6s | 없음 |
| Replicate `ryan5453/demucs` | https://replicate.com/ryan5453/demucs | "approximately $0.011 to run on Replicate". htdemucs, htdemucs_ft, htdemucs_6s 제공. "It is also open source." | 없음 |
| HF 토론의 유료 도구 운영자 | https://huggingface.co/adefossez/HTDemucs/discussions/1 | 질문자가 htdemucs를 유료 도구에서 쓴다고 밝힘 | 답변 없음 |
| Intel OpenVINO Audacity 플러그인 | https://github.com/intel/openvino-plugins-ai-audacity | "Meta's Demucs v4 model"을 OpenVINO로 옮겨 씀. 무료 배포(GPL-3.0) | 모델 라이선스 문구 없음 |
| 그 밖(StemSplitter, demucsr, demucs.net 등) | 검색 결과의 Product Hunt·AlternativeTo·집계 사이트 | Demucs 기반 유료 앱이 있다고 소개됨 | **2차 출처, 참고만** |

- 정리: **유료로 Demucs를 돌리는 곳은 실제로 있다.** 그러나 어느 곳도 Meta나 원저자의 허락을 받았다는 근거를 내놓지 않았고, Meta가 이들을 문제 삼았다는 공개 기록도 찾지 못했다(찾지 못한 것이지 없다는 뜻은 아니다). "남들도 쓴다"는 허락의 근거가 되지 않는다.

### 4. 대체 4트랙 모델 후보 (가중치 라이선스 문구가 1차 출처에 있는 것)

| 후보 | 1차 출처와 원문 | 학습 데이터 | 품질 근거 | 우리 환경 |
|---|---|---|---|---|
| **Spleeter 4stems** (Deezer) | 저장소 https://github.com/deezer/spleeter : "The code of **Spleeter** is MIT-licensed", 4stems = "Vocals / drums / bass / other separation". 릴리스 v1.4.0 https://github.com/deezer/spleeter/releases/tag/v1.4.0 : "With this release comes 3 pretrained model (2, 4, and 5 stems)." JOSS 논문(https://doi.org/10.21105/joss.02154): "source code and pre-trained models are available on github and distributed under a MIT license." ← 이 논문 문장은 연구소 12-03 조사에서 확인한 것이고, 이번에는 PDF를 읽지 못해 **재확인 못 함** | Deezer 내부 데이터(연구소 12-03 조사, 논문 인용). MUSDB 미사용 | MUSDB 기준 보컬 SDR 6.5~6.9(연구소 조사). RoFormer·Demucs보다 크게 낮음 | TensorFlow, `requires_python <3.12` → 별도 venv(3.11)와 어댑터 필요 |
| **Huge-SCNet-4stems** (Aname-Tommy) | HF API https://huggingface.co/api/models/Aname-Tommy/Huge-SCNet-4stems : `cardData: {"license":"apache-2.0"}`. README는 `license: apache-2.0` 한 줄뿐 | **불명**(카드 설명 없음) | 카드에 수치 없음 → 직접 청취 필요 | audio-separator 0.48.0 목록에 있는지 **확인 못 함**. ZFTurbo MSST 형식으로 보이나 미확인 |
| **bs_roformer_4stems_ft** (SYH99999) | HF API https://huggingface.co/api/models/SYH99999/bs_roformer_4stems_ft : `license: apache-2.0`. README는 라이선스 한 줄뿐 | **불명**. 이름의 "ft"는 다른 모델을 미세조정했다는 뜻으로 보이며, ZFTurbo 사전학습 표(https://github.com/ZFTurbo/Music-Source-Separation-Training/blob/main/docs/pretrained_models.md)의 4트랙 BS Roformer는 "trained only on MUSDB18HQ dataset"이다. 이 모델이 그것을 바탕으로 했는지는 **확인 못 함** | 카드에 수치 없음 | 위와 같음 |
| Open-Unmix UMX-HQ | Zenodo https://zenodo.org/records/3370489 : 제목 "Open-Unmix-Pytorch UMX-HQ", License "MIT License", 파일 vocals/drums/bass/other `.pth` | MUSDB18-HQ → 데이터 위험이 Demucs와 같은 종류 | 보컬 SDR 6.25(연구소 조사) | PyPI `openunmix` |
| (참고) HiDolen Mini-BS-RoFormer 4stem | 연구소 12-03 조사: HF license mit | MUSDB18-HQ | 보컬 7.4~11.0 | 어댑터 필요 |

- 제외: UVR 자체 모델 허락 문구는 Demucs 4트랙을 명시적으로 뺀다. UVR README https://github.com/Anjok07/ultimatevocalremovergui : "UVR's core developers trained all of the models provided in this package (except for the Demucs v3 and v4 4-stem models)."
- 데이터까지 깨끗하다고 1차 출처로 말할 수 있는 4트랙 후보는 **Spleeter뿐**이다. Apache 표기 모델은 "허락 문구는 있으나 계보·데이터 불명"으로, 12-03에 받아들인 Kim·UVR 조합과 같은 등급이다.
- 유료 API(Gaudio 등)는 대표 결정(12-03, "Gaudio API는 쓰지 않는다")에 따라 후보에서 뺐다.

## 우리 제품에 대한 의미

- Stem v1은 우리 서버(대표 PC 워커)에서 가중치를 실행하고 결과 4트랙만 사용자에게 준다. 가중치를 재배포하지는 않는다. 그래도 **허락 없는 상업적 실행** 자체가 문제가 될 수 있다는 점은 같다.
- 12-03 법무 문서의 등급으로 보면: htdemucs는 "허락 자체가 확인되지 않은" 최하 등급이다(그때 같은 이유로 htdemucs_ft를 보컬 분리에서 뺐다). Kim·UVR·Apache 표기 모델은 "허락은 있고 데이터만 불명", Spleeter는 "허락과 데이터 모두 확인".
- **일정 충돌:** 로드맵(`docs/company/roadmap.md`)은 Phase 2를 "결제 연결 먼저 → 볼륨 밸런싱 → 악기 분리"로 둔다. 결제가 Stem보다 먼저 열리면, Stem이 나오는 순간 이미 유료 서비스의 일부가 된다(Stem 자체가 무료여도 "유료 서비스를 위한 미끼 기능"으로 볼 여지). 그러면 설계서의 "Beta에서 먼저"라는 전제가 성립하지 않는다.
- 무료 Beta라도 회사가 곧 결제를 열 서비스이므로, CC BY-NC 정의("commercial advantage … directed towards")에 비추면 **비상업이라고 단정하기 어렵다.** 다만 htdemucs 4트랙에 CC BY-NC가 실제로 붙어 있다는 근거도 없다(원저자는 "불분명"). 판단의 기준선 자체가 흐릿하다.
- 실제 분쟁 가능성(법무팀 감): 낮다. 유료로 돌리는 곳이 여럿 있고 공개된 제재 기록을 찾지 못했다. 그러나 ① 원저자가 MIT 표기를 일부러 지운 최근 사실, ② 결제사·앱 마켓·투자 실사에서 "라이선스 불명 모델 사용"이 걸릴 수 있다는 점, ③ 우리가 12-03에 세운 "라이선스 분명한 모델" 원칙과 맞지 않는다는 점이 남는다.
- 설계서가 이미 Stem 분리기를 작은 인터페이스 뒤에 두기로 했으므로(교체 쉬움) 교체 비용은 "코드"보다 "청취 실험과 품질 차이"에서 생긴다.

## 선택지

| 선택지 | 내용 | 위험 | 비용 |
|---|---|---|---|
| A. htdemucs를 Beta·유료 모두 사용 | 지금 설계 그대로 계속 | **높음**: 원저자가 허락 불가를 밝혔고 MIT 표기도 지웠다. 결제 후 "알면서 쓴" 기간이 계속 늘어남. 결제사·실사 리스크 | 0원 |
| B. Beta에만 htdemucs, 결제 전 교체 | Stem을 결제·크레딧과 묶지 않고 "실험 기능"으로 무료 제공. 교체 기한을 날짜로 정하고 대체 청취를 지금 시작 | **중간~낮음**: 무료 Beta도 비상업이라 단정 어려움. 기한을 넘기면 A가 됨. 결제가 먼저 열리면 이 안은 성립하지 않음 | 청취 실험 GPU 시간, 교체 개발 1회 |
| C. 처음부터 대체 모델로 출시 | Apache 표기 모델(Huge-SCNet 등) 또는 Spleeter 4stems로 Stem v1을 냄 | **낮음**(Spleeter는 가장 낮음, Apache 표기 모델은 Kim·UVR과 같은 등급). 품질이 htdemucs보다 낮을 수 있음 → 기능 가치 하락 | 청취 실험, Spleeter면 별도 venv·어댑터(개발 부담 큼) |
| D. Stem 출시 보류 | 대체 모델 품질이 확인될 때까지 Stem을 미룸 | 법적 위험 없음. 로드맵 지연 | 기회비용 |
| E. 자체 학습 | 상업 이용 가능한 데이터로 4트랙 모델을 직접 학습 | 데이터 확보가 핵심 위험. 상업 이용 가능한 보컬 포함 멀티트랙 데이터셋은 이번에 **확인 못 함** | 큼(데이터·GPU·시간). 장기 과제 |

## 법무팀 추천

1. **(나) 유료 전환 후에는 htdemucs를 쓰지 않는다.** 근거: 원저자 README의 "I sadly cannot help granting a license", HF 카드에서 원저자가 MIT 표기를 직접 삭제(2026-08-31), Meta 공식 답변 부재, MUSDB의 학술 전용 조건.
2. **(가) 무료 Beta는 조건부로 허용할 수 있다(선택지 B).** 조건: Stem을 결제·크레딧과 묶지 않는다 / 결제 오픈 전 교체를 날짜로 정한다 / 화면과 `/copyright` 출처 표기에 "Demucs (Meta, 코드 MIT)"를 쓰되 가중치를 MIT라고 쓰지 않는다 / 채택 당시 원저자 README와 HF 커밋 기록을 `engine/MODELS.md`에 박제(이번 문서 근거 절 인용으로 충분).
3. **다만 결제가 Stem보다 먼저 열리는 일정이면 C로 간다.** 그 경우 Beta 전용 기간이 없어 B의 전제가 무너진다.
4. **대체 후보 청취를 지금 시작한다.** 순서 제안: Huge-SCNet-4stems·bs_roformer_4stems_ft(품질 기대, Apache 표기, 데이터 불명) → 품질이 모자라면 Spleeter 4stems(가장 깨끗, 품질 낮음, 개발 부담). Apache 표기 모델을 채택하면 12-03 Kim 때처럼 카드 커밋 해시·날짜·가중치 SHA-256을 박제한다.

## 전문가(변호사) 확인이 필요한 지점

1. 학습 데이터의 이용 제한(MUSDB "academic purposes", CC BY-NC-SA 트랙)이 **그 데이터로 학습한 가중치를 쓰는 제3자**에게 법적으로 미치는지(한국·미국 각각). 법무팀은 공식 견해를 찾지 못했다.
2. 명시적 라이선스가 없는 가중치를 서버에서 실행만 하는 행위가 한국 저작권법상 무엇에 해당하는지(가중치의 저작물성 포함), 그리고 계약법상 문제(코드 MIT의 범위 해석).
3. 결제 오픈 전 무료 Beta가 CC BY-NC류의 "비상업"에 해당할 수 있는지.
4. Apache-2.0 표기 커뮤니티 모델의 계보가 MUSDB 학습 모델에서 시작했을 경우, 표기한 사람이 허락할 권리가 있었는지와 우리에게 남는 위험.
5. 해외(미국·EU) 출시 시 위 판단이 달라지는지(12-03 문서의 3번 결정과 같은 시점에 묶어 확인 권고).

## 확인 못 한 것 (모음)

- `dl.fbaipublicfiles.com` 배포처의 라이선스 문구·파일 헤더.
- HF 카드에서 지워진 줄의 정확한 원문(요약상 MIT).
- Meta 공식 답변, Meta가 Demucs 상업 이용을 문제 삼은 기록(찾지 못함).
- Spleeter JOSS 논문의 MIT 문장 재확인(12-03 연구소 확인에 기댐).
- Huge-SCNet-4stems·bs_roformer_4stems_ft의 학습 데이터·계보, audio-separator 0.48.0 지원 여부.
- 상업 이용 가능한 보컬 포함 멀티트랙 학습 데이터셋의 존재.

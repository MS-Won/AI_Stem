# 커뮤니티 분리 모델의 학습 데이터 위험 검토

- 작성: 법무팀, 2026-12-03
- 요청(대표 결정 2026-12-03 (3)): Kim Mel-Band RoFormer(MIT, 학습 데이터 미공개), UVR-MDX-NET-Inst_HQ_4(MIT·출처 표기)를 상업 서비스에 쓸 때의 쟁점과 선택지.
- 성격: 법률 자문이 아니다. 쟁점과 선택지를 정리한 것이고, 결정은 대표가 한다.
- 함께 볼 문서: 연구소 조사 `docs/company/research/2026-12-03-licensed-models.md`, `engine/MODELS.md`.

## 대표 결정 필요

1. **위험 수용 수준.** 법무팀 추천: Kim + UVR Inst_HQ_4 조합을 "기록·표기·대체 경로를 갖춘 채로" 받아들인다(선택지 A). 지금 쓰는 BS-RoFormer viperx·htdemucs_ft보다 위험이 분명히 낮다. → 승인 / 수정
2. **원저자에게 확인 메일을 보낼지.** Kim(KimberleyJSN)과 UVR 개발진에게 "상업 서비스에서 가중치를 쓰는 것이 MIT 범위인지, 학습 데이터에 이용 제한이 있는지"를 묻는다. 비용 0원, 답이 안 올 수 있다. 발신 주소와 이름을 무엇으로 할지 대표가 정해야 한다. → 보냄 / 보내지 않음
3. **해외 출시(특히 미국·EU) 전 재검토 시점.** 추천: 해외 결제를 열기 전 변호사 확인 한 번.

## 요약 (3줄)

1. 두 모델 모두 **가중치 사용 허락(MIT)은 1차 출처로 확인**되지만, **학습 데이터가 무엇이고 그 데이터를 쓸 권리가 있었는지는 공개되지 않았다.** MIT는 "있는 그대로" 제공하며 아무것도 보증하지 않는다.
2. 학습 데이터 문제의 1차 책임은 학습한 사람에게 있고, 이미 학습된 분리 모델을 **쓰기만 하는** 쪽의 책임을 다룬 한국 판결이나 정부 안내는 **찾지 못했다.** 분리 모델은 입력 음원만으로 결과를 만들어 학습곡을 다시 내놓는 구조가 아니라서 출력물로 번지는 위험은 작다고 본다(법무팀 해석).
3. 남는 위험은 ① 라이선스가 나중에 바뀌거나 허락할 권리가 없었다고 밝혀지는 경우, ② 평판·플랫폼 문제다. 채택 당시 기록 보존, 출처 표기, 대체 모델(Spleeter·Gaudio API) 준비로 줄일 수 있다.

## 쟁점

1. "MIT"라고 적힌 가중치를 상업 서비스(우리 서버에서 실행, 결과물만 사용자에게 제공)에 쓰는 것이 허락 범위인가.
2. 학습 데이터에 권리 없는 음원이 들어 있었다면, 그 모델을 쓰는 우리에게 책임이 생길 수 있는가.
3. 라이선스 표기가 바뀐 이력(Kim)이나 "UVR 자체 모델" 범위 해석(Inst_HQ_4)에서 생기는 불확실성.
4. 위험을 줄이는 방법과 비용.

## 근거

### 1. 모델별 1차 출처 (2026-12-03 확인)

**Kim Mel-Band RoFormer (`vocals_mel_band_roformer.ckpt` = 원저자 `MelBandRoformer.ckpt`)**
- Hugging Face 원저자 저장소 https://huggingface.co/KimberleyJSN/melbandroformer — 라이선스 메타데이터 "License: mit". 카드 본문은 비어 있다("README.md exists but content is empty"). 학습 데이터·용도·면책 문구 없음.
- 원저자 GitHub README https://github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model
  - "This model performs slightly better than the paper equivalent due to training with more data."
  - "You can also contribute by adding to my dataset which is used to train the model."
  - "aufr33 + Anjok + bascurtiz for helping contribute to the dataset"
  - 가중치 위치: "Download the model - https://huggingface.co/KimberleyJSN/melbandroformer/blob/main/MelBandRoformer.ckpt"
  - 저장소에 LICENSE 파일과 라이선스 문구가 **없다**.
- 라이선스 이력(연구소 조사, HF 커밋 기록): `unknown`(2024-08-06) → `gpl-3.0`(2025-06-17) → `mit`(2026-04-22). 법무팀은 커밋 기록을 다시 열어 보지 않았다 → 연구소 확인을 그대로 인용.
- 파일 동일성: audio-separator 0.48.0 목록 파일의 SHA-256 `87201f4d…7559e`가 원저자 HF 파일과 같다(연구소 확인).

**UVR-MDX-NET-Inst_HQ_4**
- UVR README https://github.com/Anjok07/ultimatevocalremovergui
  - "UVR's core developers trained all of the models provided in this package (except for the Demucs v3 and v4 4-stem models)."
  - "For all third-party application developers who wish to use our models, please honor the MIT license by providing credit to UVR and its developers."
  - 학습 데이터에 대한 문구 없음. 크레딧에 "ZFTurbo: Created & trained the weights for the new MDX23C models" — MDX23C는 UVR 개발진 학습이 아님.
- audio-separator가 내려받는 Inst_HQ_4 파일이 UVR 공식 배포본과 같은 파일인지(해시)는 **확인 못 함**. 연구소가 채택 전에 확인해야 한다.

**MIT 라이선스 원문** https://opensource.org/license/mit
- "Permission is hereby granted, free of charge, to any person obtaining a copy of this software ... to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies"
- "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
- "THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND"

**비교: 학습 데이터 문제가 명시된 사례**
- Demucs 원저자 README https://github.com/adefossez/demucs: "The license of the weights is not clear: MusDB contains some data that were only usable for research purpose." (연구소 조사 인용) → 이미 상업 불가로 판단.
- MUSDB18 https://sigsep.github.io/datasets/musdb.html: "the tracks can only be used for academic purposes" (연구소 조사 인용).
- 즉 Kim·UVR은 "데이터가 학술용이라고 밝힌" 경우가 아니라 "데이터를 밝히지 않은" 경우다. 위험의 성격이 Demucs와 다르다.

### 2. 한국법

출처: 저작권법 https://www.law.go.kr/법령/저작권법 (조문 문구는 IT위키 전재본으로 확인했다. 2차 전재본이므로 현행 원문과 대조가 필요하다: https://itwiki.kr/w/저작권법_제124조, https://itwiki.kr/w/저작권법_제35조의5)

- 제35조의5①(공정한 이용): "저작물의 통상적인 이용 방법과 충돌하지 아니하고 저작자의 정당한 이익을 부당하게 해치지 아니하는 경우에는 저작물을 이용할 수 있다." ②: 이용 목적·성격, 저작물 종류, 이용 비중, 시장에 미치는 영향을 고려.
  → 한국에는 AI 학습(텍스트·데이터 마이닝)을 따로 허용하는 조항이 없어, 학습이 적법한지는 이 일반 조항으로 따진다. 학습에 대한 국내 판결은 **찾지 못했다.**
- 제124조①3호: "프로그램의 저작권을 침해하여 만들어진 프로그램의 복제물 ... 을 그 사실을 알면서 취득한 자가 이를 업무상 이용하는 행위"는 침해로 본다.
  → 업무상 이용자에게 책임이 생기는 길이 법에 있다는 뜻이다. 다만 ① 대상이 "프로그램 저작권 침해 복제물"이고, ② "그 사실을 알면서" 취득해야 한다. 학습 데이터(음원) 권리 문제가 가중치를 "프로그램 저작권 침해 복제물"로 만드는지는 매우 불확실하다(법무팀 해석, 전문가 확인 지점). 반대로 **가중치 배포자에게 배포 권한이 없다는 사실을 알고도 쓰면** 이 조항에 가까워진다 → 라이선스가 "불명"인 모델을 계속 쓰는 것이 더 위험한 이유.
- 제124조①2호: 침해로 만들어진 "물건"을 그 사실을 알고 "배포할 목적으로 소지"하는 행위. 우리는 가중치를 배포하지 않고 서버에서만 실행하므로 해당 가능성은 낮다고 본다(법무팀 해석).
- 2026-01-29 국회를 통과한 저작권법 개정에 고의 침해 손해액 최대 5배 배상(제125조④)이 들어갔다는 보도가 있다(2차, 뉴시스 https://www.newsis.com/view/NISX20260129_0003495382 , 법률신문 https://www.lawtimes.co.kr/news/articleView.html?idxno=217253). 현행 조문은 직접 확인 못 함. "알면서" 쓰는 상황을 피해야 하는 이유가 더 커졌다.
- AI 학습 면책 입법: 국가AI전략위원회가 학습 목적 저작물 이용의 불확실성을 줄이는 법 개정을 권고했으나, "뉴스나 출판, 음악 등 저작권자와 거래 시장이 명확한 경우에는 적용되지 않는다고 해명"했다는 보도(2차, 경향신문 https://www.khan.co.kr/article/202601152120005/). 음악 학습에 대한 면책이 곧 생길 것으로 기대하기 어렵다.

### 3. 해외
- 미국·EU에서 "학습된 모델을 쓰기만 하는 회사"에게 학습 데이터 책임을 물은 판결은 **확인 못 함**(이번에 찾지 않음). 해외 출시 전 별도 검토가 필요하다.

## 우리 제품에 대한 의미

- **지금보다 나아진다.** 현재 Beta 모델(BS-RoFormer viperx 1297: 라이선스 불명, htdemucs_ft: 원저자가 "불분명"이라고 함)은 "허락 자체가 확인되지 않은" 상태다. Kim·UVR로 바꾸면 최소한 "허락은 있고, 데이터만 불명"인 상태로 올라간다.
- **출력물로 번지는 위험은 작다고 본다.** 분리 모델은 사용자가 올린 곡을 나누는 것이지 학습곡을 생성해 내놓지 않는다. 결과물에 학습 데이터의 표현이 들어갈 경로가 사실상 없다(법무팀 해석). 반목표 A1(원곡 믹스 정보만 사용)도 이 점을 뒷받침한다.
- **남는 위험 세 가지.**
  1. 라이선스 변동: Kim은 1년 반 사이 표기가 세 번 바뀌었다. 나중에 비상업으로 바뀌면 그때부터 쓸 수 없을 수 있다. MIT로 받은 판(채택 시점 스냅숏)은 계속 쓸 수 있다고 보는 것이 일반적이지만 **확인 못 함**(전문가 확인 지점).
  2. 허락할 권리 문제: 학습 데이터 기여자(aufr33, Anjok, bascurtiz)가 모은 데이터의 출처를 모른다. 데이터 권리자가 나서면 원저자의 허락이 흔들릴 수 있다. 그 경우 우리는 "몰랐다"는 사정과 채택 당시 기록이 중요하다.
  3. 평판·제휴: 음원 권리자나 제휴처(유통사 등)가 "학습 데이터가 깨끗한 모델"을 요구할 수 있다. 결제·B2B 단계에서 문제될 수 있다.
- MIT 조건(저작권 고지 포함)은 "복제물이나 상당 부분"을 배포할 때 붙는다. 우리는 가중치를 배포하지 않지만, UVR이 출처 표기를 요청했으므로 화면 하단 표기는 계속한다(이용약관 제15조, 저작권 안내 7항과 맞춤).

## 선택지 (각 위험·비용)

| 선택지 | 내용 | 위험 | 비용·일 |
|---|---|---|---|
| A. 채택 + 위험 관리 | Kim + UVR Inst_HQ_4로 교체. 채택 시점 HF·GitHub 카드 원문·커밋 해시·날짜·가중치 SHA-256을 `engine/MODELS.md`에 박제. 화면 하단 출처 표기. 라이선스 변동을 분기마다 확인. 대체 경로(아래 C·D) 준비 | 낮음~중간. 데이터 불명은 남음 | 0원. 청취 실험 약 1.5시간(연구소 계획), 기록 작업 반나절 |
| B. A + 원저자 확인 메일 | A에 더해 Kim·UVR 개발진에게 상업 이용과 데이터 제한 여부를 서면으로 물음 | A보다 낮음(답을 받으면). 답이 없어도 "확인하려 했다"는 기록이 남음 | 0원. 답이 안 올 수 있음. 발신자 정보 노출 |
| C. Gaudio API로 분리 | 분리를 유료 API로 넘김 | 학습 데이터 책임은 Gaudio 쪽. 단 Gaudio 약관의 보증·면책 조항은 **확인 못 함**(별도 문서 `2026-12-03-gaudio-api-terms.md`). 개인정보 수탁자 추가, 24시간 삭제 약속과 충돌 가능 | 곡당 약 $0.29~(4분 30초, HQ 보컬 1스템 기준). 백엔드 개발 필요 |
| D. Spleeter 2stems | Deezer 자체 데이터, 논문에 사전학습 모델 MIT 명시 | 가장 깨끗함 | 품질 크게 낮음. 별도 Python 3.11 환경·어댑터 개발 |
| E. 직접 학습 | 권리 확인된 데이터로 자체 모델 학습 | 데이터 확보가 관건 | 데이터 비용·GPU 시간 큼. 지금 단계에 맞지 않음 |
| F. 현재 모델 유지 | viperx·htdemucs_ft 계속 사용 | **가장 높음**: 허락 자체가 불명. "불명인 줄 알면서" 쓰는 기간이 길어짐 | 0원 |

## 법무팀 추천

1. **A를 하고, 가능하면 B를 더한다.** 무료 Beta 동안 바꾸는 것이 가장 좋다. 결제를 열기 전에는 반드시 바꾼다(2026-12-02 D1 결정과 같은 방향).
2. 채택 기록에 넣을 것: HF 저장소 URL·커밋 해시·날짜, 라이선스 메타데이터 원문, GitHub README 원문 사본, 가중치 SHA-256, UVR README의 허락 문장과 그 날짜, Inst_HQ_4 파일이 UVR 공식 배포본과 같은지 확인 결과.
3. 대체 경로를 문서로 준비: Kim 라이선스가 바뀌면 SYH Big SYHFT V1(MIT, Kim 파생이라 같은 계보 위험), 최후에는 Spleeter, 유료로는 Gaudio API.
4. 이용약관에 "쓰는 모델은 바뀔 수 있다"(제15조)를 이미 넣었다. 모델 이름을 약관에 박지 않는다.

## 전문가(변호사) 확인이 필요한 지점

1. 학습 데이터에 권리 없는 음원이 섞였을 가능성이 있는 MIT 가중치를, 그 사정을 모르는 상태에서 서버에서 실행해 서비스하는 경우 한국법상 책임이 생길 수 있는지(제124조①3호 포함).
2. 원저자가 라이선스를 MIT에서 다른 것으로 바꾸거나 철회할 때, 이미 MIT로 받은 가중치를 계속 쓸 수 있는지.
3. UVR README의 허락 문장("our models ... honor the MIT license by providing credit")이 개별 모델 파일에 대한 유효한 라이선스로 충분한지.
4. 미국·EU 출시 시 같은 구조의 위험(해외 판례·규제).

## 확인 못 한 것

- Kim 모델 학습 데이터의 구성과 출처, 기여자 데이터의 권리 상태.
- UVR Inst_HQ_4 학습 데이터, audio-separator 배포 파일과 UVR 공식 파일의 해시 일치.
- Kim HF 라이선스 변경 이력(법무팀이 직접 다시 열어 보지 않음. 연구소 조사 인용).
- 학습된 모델 이용자 책임에 관한 국내외 판결·정부 안내.
- 2026 개정 저작권법 제125조④ 현행 문구(보도로만 확인).

## 출처

- Kim HF: https://huggingface.co/KimberleyJSN/melbandroformer
- Kim GitHub: https://github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model
- UVR GitHub: https://github.com/Anjok07/ultimatevocalremovergui
- MIT 라이선스: https://opensource.org/license/mit
- Demucs README(연구소 인용): https://github.com/adefossez/demucs
- MUSDB18(연구소 인용): https://sigsep.github.io/datasets/musdb.html
- 저작권법: https://www.law.go.kr/법령/저작권법 (2차 전재본 https://itwiki.kr/w/저작권법_제124조 , https://itwiki.kr/w/저작권법_제35조의5)
- (2차, 보도) 저작권법 개정 통과: https://www.newsis.com/view/NISX20260129_0003495382 , https://www.lawtimes.co.kr/news/articleView.html?idxno=217253
- (2차, 보도) AI 학습 저작물 이용 권고와 음악 제외 해명: https://www.khan.co.kr/article/202601152120005/

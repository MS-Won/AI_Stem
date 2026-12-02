# 라이선스가 분명한 분리 모델 조사 (2026-12-03, 연구소)

> 대표 결정(2026-12-03): 분리 모델을 라이선스가 분명한 것으로 바꾼다. 돈이 드는 선택지는 대표와 함께 정한다.
> 이번 작업은 조사와 보고만 했다. 엔진 코드는 바꾸지 않았고 GPU 분리도 돌리지 않았다(대표 PC 워커가 사용 중).
> 근거는 1차 출처(저장소 README·LICENSE, 원저자 Hugging Face 카드·API, Zenodo 기록, 논문)만 썼다. 미러·재배포 저장소는 근거로 쓰지 않았다.

## 1. 질문
- 보컬/반주 분리에 쓸 수 있고 **가중치까지** 상업 이용 가능한 라이선스가 명시된 공개 모델이 있는가?
- 그 모델의 품질, audio-separator 0.48.0에서 바로 쓸 수 있는지, RTX 3060에서 돌아가는지는 어떤가?
- 돈을 내는 선택지는 무엇이고 비용은 얼마인가?

## 2. 결론 먼저
1. **현재 두 모델 모두 라이선스가 '불명'이다.** BS-RoFormer viperx 1297은 기존 판단과 같다. htdemucs_ft는 **원저자가 직접 "가중치 라이선스가 불분명하다"고 적었다**(아래 3-3). 그래서 Demucs도 함께 바꿔야 한다.
2. 바로 바꿀 수 있는 무료 1순위는 **Kim Mel-Band RoFormer(`vocals_mel_band_roformer.ckpt`, MIT)와 UVR MDX-Net Inst HQ(`UVR-MDX-NET-Inst_HQ_4.onnx`, UVR이 "MIT, 출처 표기" 요청)** 조합이다. 둘 다 audio-separator 목록에 있다. 그래서 `DEFAULT_MODELS` 두 줄만 바꾸면 된다(청취 승인 후). 목록 SDR은 Kim 보컬 12.6으로 현재 모델(11.8)보다 높다.
3. 남는 위험은 **학습 데이터**다. 커뮤니티 모델은 학습 데이터 출처를 밝히지 않는다. 라이선스 문구가 MIT여도 데이터 권리까지 확인된 것은 아니다. 데이터 출처까지 깨끗한 것은 Spleeter(Deezer 내부 데이터, 논문에 MIT 명시)와 musetric student(CC 데이터 목록 공개)뿐이다. 다만 Spleeter는 품질이 크게 낮다. musetric student는 Kim 계열 teacher를 증류한 모델이다.
4. 유료로는 **Gaudio Lab API**($0.065/분, 4분 30초 곡 하나에 약 $0.29)가 가장 현실적이다. 기존 실험에서 라이브 끊김이 가장 적었던 비교 기준(Gaudio Studio 25회, 우리 모델 40~72회)과 같은 회사다. 약관(출력물 상업 이용, 재판매 가능 여부)은 아직 확인하지 않았다. → 대표 결정 항목.

## 3. 후보별 근거

### 3-1. Kim Mel-Band RoFormer 보컬 모델 — MIT (가장 유력)
- 1차 출처: 원저자 HF 저장소 https://huggingface.co/KimberleyJSN/melbandroformer
  - 카드 원문(현재): `license: mit` (HF API 태그 `license:mit`)
  - 원저자 GitHub README(https://github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model)가 가중치 다운로드 위치로 이 HF 파일을 직접 가리킨다: "Download the model - https://huggingface.co/KimberleyJSN/melbandroformer/blob/main/MelBandRoformer.ckpt"
  - **주의(라이선스 이력)**: README 커밋 기록을 보면 `license: unknown`(2024-08-06), `license: gpl-3.0`(2025-06-17), `license: mit`(2026-04-22) 순서로 바뀌었다. 지금은 MIT다. 바뀐 이력이 있으므로 채택하면 **현재 카드의 스냅숏(커밋 `ac9b0614…`)과 날짜를 기록해 둔다.**
  - GitHub 저장소에는 LICENSE 파일이 없다(GitHub API `license: None`).
  - 학습 데이터: "training with more data". 기여자 "aufr33 + Anjok + bascurtiz for helping contribute to the dataset". 데이터 출처는 밝히지 않았다.
- **audio-separator 0.48.0 파일과 같은 파일인지 확인**: 목록의 `vocals_mel_band_roformer.ckpt`(이름 "MelBand Roformer | Vocals by Kimberley Jensen") SHA-256 `87201f4d…7559e`가 원저자 HF의 `MelBandRoformer.ckpt` LFS oid와 **완전히 같다**.
- 품질: audio-separator 목록 vocals SDR **12.60**(현재 BS-RoFormer 1297은 11.77). ZFTurbo MSST 사전학습 표(https://github.com/ZFTurbo/Music-Source-Separation-Training/blob/main/docs/pretrained_models.md)에서 같은 기준으로 vocals 10.98, viperx BS-RoFormer는 10.87.
- 출력 스템: vocals / other. 우리 `separate.py`는 instrumental이 없으면 나머지 스템의 합을 반주로 쓰므로 코드 변경 없이 동작한다.
- RTX 3060: 파일 913MB. 같은 Mel-RoFormer 계열(unwa Inst V2)이 이미 이 PC에서 돌았다(곡당 236초). 가능.

### 3-2. UVR MDX-Net 자체 모델 (Inst HQ 1~5, Voc FT, KARA 등) — "MIT, 출처 표기"
- 1차 출처: https://github.com/Anjok07/ultimatevocalremovergui README (2026-10-06 수정본)
  - "UVR's core developers trained all of the models provided in this package (except for the Demucs v3 and v4 4-stem models)."
  - "For all third-party application developers who wish to use our models, please honor the MIT license by providing credit to UVR and its developers."
  - 저장소 LICENSE는 MIT(GitHub API `spdx_id: MIT`).
- 해석: 모델을 만든 UVR 개발진이 **제3자 앱 개발자에게 MIT 조건(출처 표기)으로 모델 사용을 허락**한 문장이다. 이전 판단(MODELS.md)은 "viperx 모델은 언급 없음"이었다. 그 판단은 맞지만, **UVR 이름이 붙은 자체 모델(UVR-MDX-NET-*, UVR_MDXNET_*, *_HP-UVR.pth)은 이 문장의 대상**으로 볼 수 있다.
  - 단서: README 크레딧에는 "ZFTurbo - Created & trained the weights for the new MDX23C models"가 있다. 그래서 MDX23C는 대상에서 뺀다. 또 지금 UVR 다운로드 목록에는 viperx·Kim처럼 핵심 개발진이 아닌 사람의 모델도 있다. 따라서 "all of the models"는 **UVR 이름이 붙은 모델에만** 적용한다. Kim_Vocal_1/2, Kim_Inst(.onnx)는 학습자가 Kim인지 UVR인지 1차 출처로 가릴 수 없으므로 제외한다.
  - 다른 사례: musetric이 UVR KARA 2를 증류한 모델 카드에 "UVR MDX-Net KARA 2 ... trained by the developers of Ultimate Vocal Remover, MIT"라고 같은 해석을 적었다(https://huggingface.co/musetric/mel-band-roformer-duality-kara2-student). 참고용이다.
- 품질(audio-separator 목록): `UVR-MDX-NET-Inst_HQ_4.onnx` inst **15.5** / vocals 8.8. `UVR-MDX-NET-Inst_HQ_3.onnx` inst 15.4. `UVR-MDX-NET-Voc_FT.onnx` vocals 10.2 / inst 15.4. 현재 BS-RoFormer inst 16.5보다 낮다.
- 역할: 현재 htdemucs_ft 자리(구조가 다른 두 번째 모델, 앙상블 다양성)에 맞다. MDX-Net은 스펙트로그램 U-Net이라 RoFormer와 구조가 다르다.
- RTX 3060: ONNX라 onnxruntime-gpu 1.32.0(설치됨)으로 돈다. **이 PC에서 ONNX CUDA 실행은 아직 검증하지 않았다**(MODELS.md 실행 환경 메모). 첫 청취 실험 때 같이 확인한다.
- 조건: 출처 표기. 화면 하단 크레딧(4단계에서 이미 넣음)에 "UVR(Ultimate Vocal Remover) 및 개발진"을 남기면 된다.

### 3-3. Demucs (htdemucs_ft 등) — 불명 (원저자 명시)
- 1차 출처: 원저자 Alexandre Défossez가 관리하는 저장소 https://github.com/adefossez/demucs README "License":
  > "Demucs code is released under the MIT license as found in the LICENSE file.
  > The license of the weights is not clear: MusDB contains some data that were only usable for research purpose.
  > I sadly cannot help granting a license, both coming from Meta custom data, or from the original MusDB data.
  > The 6 source variant of htdemucs was trained only on Meta internal dataset, which likely means CC-NC-BY license is applicable ..."
- facebookresearch/demucs README에는 "Demucs is released under the MIT license"만 있다(코드). htdemucs는 "Trained on MusDB + 800 songs"다.
- MUSDB18 데이터 페이지(https://sigsep.github.io/datasets/musdb.html): "the tracks can only be used for academic purposes", 일부 트랙은 CC BY-NC-SA.
- **판단: 상업 이용 불가로 본다.** 현재 DEFAULT의 htdemucs_ft도 바꿔야 한다. (누출 측정 판정용처럼 내부 실험에만 쓰는 것은 별개다.)

### 3-4. Spleeter (Deezer) — MIT, 사전학습 모델 포함 명시 (데이터도 가장 깨끗)
- 1차 출처:
  - 저장소 README https://github.com/deezer/spleeter: "The code of **Spleeter** is MIT-licensed". 가중치에 대한 별도 문구는 없다.
  - **JOSS 논문**(저자 = Deezer Research, https://doi.org/10.21105/joss.02154) 3쪽: "Spleeter ... source code and pre-trained models are available on github and distributed under a MIT license."
  - 같은 논문 2쪽: "The models were trained on Deezer's internal datasets (noteworthily the Bean dataset ...)". 위키: "The pre-trained models were trained on a large private dataset." → MUSDB를 쓰지 않았다.
  - 가중치는 GitHub 릴리스 v1.4.0(2019-10-28)의 `2stems.tar.gz` 등이다. 릴리스 문구: "With this release comes 3 pretrained model (2, 4, and 5 stems)."
  - README는 LLM 에이전트가 라이선스를 문의하지 말라고 적었다. 그래서 문의하지 않는다.
- 품질: MUSDB18 test 4stems vocals SDR 6.55(mask) / 6.86(MWF)(논문 표, 위키). 2019년 U-Net이다. RoFormer 계열(MUSDB 기준 보컬 10~12대)보다 **크게 낮다**. audio-separator 목록 기준과는 측정 방식이 다르므로 숫자를 그대로 비교하면 안 되지만, 차이가 크다.
- audio-separator 0.48.0: **없음**. TensorFlow 2.12, PyPI `spleeter 2.4.2`가 `requires_python <3.12`라서 우리 venv(3.12)에 못 깐다. 쓰려면 별도 venv와 어댑터 코드가 필요하다.
- RTX 3060: 가볍다(논문: GPU에서 실시간의 100배). 문제없다.
- 용도: 다른 후보의 라이선스가 흔들릴 때를 위한 **최후 안전판**이다.

### 3-5. Open-Unmix — umxhq/umx는 MIT, umxl은 비상업
- 1차 출처: https://github.com/sigsep/open-unmix-pytorch README와 Zenodo 기록
  - umxl: "Note, that the weights are only licensed for non-commercial use (CC BY-NC-SA 4.0)." Zenodo 5069601 license `cc-by-nc-sa-4.0`. → **불가**
  - umxhq: Zenodo 3370489 license `mit-license`. umx: Zenodo 3370486 `mit-license`. → 라이선스 문구는 MIT
  - 하지만 umxhq/umx는 MUSDB18(학술 전용 데이터)로 학습했다("trained on MUSDB18-HQ"). 데이터 쪽 위험이 Demucs와 같다.
- 품질: vocals SDR UMXHQ 6.25, UMX 6.32(README 표). Spleeter 수준이다.
- audio-separator: 없음(PyPI `openunmix 1.3.0`, Python ≥3.9이라 설치는 된다).
- 판단: 품질도 낮고 데이터 위험도 있어 **추천하지 않는다.**

### 3-6. 그 밖의 HF 후보 (원저자가 라이선스를 적은 것만)
| 모델 (원저자 HF) | license 필드 | 품질 근거 | audio-separator | 비고 |
|---|---|---|---|---|
| SYH99999/MelBandRoformerBigSYHFTV1Fast (`MelBandRoformerBigSYHFTV1.ckpt`) | mit | 목록 vocals 12.26 | **있음**(SHA-256 `e2327e3e…955f` HF와 일치) | Kim 모델 파인튜닝(이름 "MelBand Roformer Kim \| Big SYHFT V1"). 1.48GB라 느릴 수 있음. Kim의 MIT에 기대므로 3-1의 대체 후보 |
| Aname-Tommy/Mel-Band-Roformer_Duality (`duality_v1.ckpt`) | apache-2.0 | musetric 카드: MUSDB18-HQ vocals 중앙값 12.09 | **없음**(목록에 없는 파일은 0.48.0 `download_model_files`가 ValueError) | 계보: Kim(MIT) → SYH99999 MergedSYHFTBeta1(MIT) → Duality(Apache). 쓰려면 어댑터 코드 필요 |
| musetric/mel-band-roformer-duality-kara2-student | apache-2.0 | vocals 11.24(MUSDB18-HQ), 리드/백보컬 분리 | 없음(자체 클래스) | **학습 데이터를 CC BY/CC0만으로 쓰고 목록(`training-data.csv`)을 공개**("No NonCommercial, NoDerivatives or ShareAlike material"). 다만 teacher(Duality, KARA 2)의 데이터는 그대로 이어받는다. 합창 = 백보컬 판정 연구에 흥미로움 |
| Aname-Tommy/Mel_Band_Roformer_Full_Scratch | mit | 수치 없음 | 없음 | "trained from scratch on a custom-built dataset". 데이터 미공개 |
| HiDolen/Mini-BS-RoFormer 계열 | mit | 4stem vocals 7.4~11.0(MUSDB val) | 없음 | MUSDB18-HQ로 학습 → 데이터 위험 |
| SYH99999/bs_roformer_4stems_ft, Aname-Tommy/Huge-SCNet-4stems | apache-2.0 | 카드에 수치·설명 없음 | 없음 | 근거 부족 |
| Sucial/Chorus_Male_Female_BS_Roformer | cc-by-nc-sa-4.0 | - | 있음 | **비상업 → 불가** |
| anvuew dereverb | gpl-3.0 | - | 있음 | 분리용 아님 |
- 제외: `puar-playground/bs-roformer`(MIT 표기)는 viperx 가중치를 다시 올린 비공식 패키징이다. 원저자가 아니므로 라이선스 근거가 될 수 없다. `mlx-community/*`, `*-GGUF`, `*-onnx` 같은 변환 미러도 같은 이유로 제외했다.
- unwa·Gabox·becruily 모델(`pcunwa/*`, `GaboxR67/*`, `becruily/*`)은 HF license 필드가 **비어 있다** → 불명.
- ZFTurbo MSST 저장소는 코드만 MIT이고, 가중치 라이선스 문구는 없다. SCNet 등은 MUSDB로 학습했다 → 제외.

## 4. 유료 선택지 (대표와 정할 항목)
| 선택지 | 가격(1차 출처) | 4분 30초 곡 1개 | 확인할 것 |
|---|---|---|---|
| **Gaudio Lab API** (https://www.gaudiolab.com/developers/resources/pricing) | `gsep_music_hq_v1` $0.0650/분, `gsep_music_shq_v1` $0.1000/분. 최소 $20(월 구독 또는 1회 충전) | 약 $0.29(HQ) / $0.45(SHQ) | 약관(https://www.gaudiolab.com/gaudio-studio/docs/terms)에서 출력물 상업 이용과 우리 서비스에서 재가공·판매 가능 여부. 2-stem 모드가 있는지(데모는 Vocal/Drum/Bass/…). 한국 회사라 계약·세금이 쉬울 수 있음 |
| Fadr API (https://fadr.com/docs/api-billing) | "US$0.05 per minute of audio". Fadr Plus 구독 필수, 청구 기준 $10부터 | 약 $0.23 + 구독료 | 약관의 상업 이용 조건, 품질 미검증 |
| Music.AI(Moises), AudioShake, LALAL.AI | 공식 API 단가를 공개하지 않음(영업 문의, 크레딧 구매) | - | 견적 필요. 3자 사이트 수치는 서로 달라 근거로 쓰지 않음 |
| UVR/viperx 등 커뮤니티 제작자와 상업 라이선스 계약 | 공개 가격 없음 | - | 개별 연락이 필요하다. Demucs 저자는 "Do not write me to ask about it"이라고 적어 불가 |
- 비용 감: 월 100곡이면 Gaudio HQ 약 $29(약 4만 원)다. 무료 Beta 동안 외부 API를 쓰면 매출 없이 비용만 생긴다. 반대로 API로 가면 대표 PC GPU 워커가 필요 없어지는 이점도 있다(속도·가동 시간).
- 우리 엔진은 분리 결과(보컬·반주)를 받아 합창 구간을 복구한다. 그래서 API를 써도 반목표 A1(원곡 믹스 정보만 사용)은 지킬 수 있다. 다만 `separate.py`에 API 백엔드를 새로 만들어야 한다.

## 5. 추천 순위
1. **Kim Mel-Band RoFormer(MIT) + UVR-MDX-NET-Inst_HQ_4(MIT·출처 표기)** — 무료이고, 0.48.0에서 바로 쓸 수 있고, 코드는 `DEFAULT_MODELS` 두 줄만 바뀐다. 보컬 SDR은 현재보다 높다. 위험: Kim 라이선스가 두 번 바뀐 이력, 학습 데이터 미공개.
2. **Gaudio Lab API(유료)** — 기존 실험에서 라이브 끊김이 가장 적었다. 라이선스는 계약으로 정리된다. 위험: 비용, 약관 미확인, API 백엔드 개발 필요. 1순위 청취 결과가 라이브에서 부족하면 우선 검토한다.
3. **Spleeter 2stems(MIT, Deezer 자체 데이터)** — 라이선스와 데이터 출처가 가장 깨끗한 안전판이다. 위험: 품질이 크게 낮고 별도 venv(Python 3.11)가 필요하다. 1·2순위가 모두 막힐 때만 쓴다.
- (참고) 1순위의 첫 모델을 바꿀 대안: SYH Big SYHFT V1(MIT, 목록에 있음). 어댑터 개발을 감수할 수 있다면 Aname Duality(Apache)도 있다.

## 6. 교체 시 청취 비교 계획 (실행은 GPU가 비고 대표가 승인한 뒤)
- 곡: `Test AR/`의 3곡(낡은 침대, 소리도둑 유봉 AR[라이브], Do You Hear The People Sing Royal Variety 2025). 레미제라블 25주년 38트랙에서는 합창이 큰 곡 3개를 고른다: `18 - 13. The Peoples Song(Do You Hea.mp3`, `36 - 29. Epilogue #2(Do You Hear).mp3`, `05 - 3. The Docks 1 (Lovely Ladies).mp3`. (38트랙이 원곡인지 MR인지는 대표 확인이 필요하다. MR이면 "보컬 없는 곡을 망가뜨리지 않는지" 확인용으로 쓴다.)
- 1단계, 단일 모델 비교(코드 변경 없음):
  `cd engine && .venv/Scripts/python scripts/model_trial.py --songs "../Test AR" --out out/phase0 --models "vocals_mel_band_roformer.ckpt,UVR-MDX-NET-Inst_HQ_4.onnx,UVR-MDX-NET-Voc_FT.onnx,MelBandRoformerBigSYHFTV1.ckpt"`
  기존 모델 결과는 `stems_cache/`에 있으므로 재사용된다. 끊김 수, 두께, 누출 dB를 기존 표(MODELS.md '교체 후보 실험')와 비교한다. 누출 판정 모델(LEAK_MODEL)은 htdemucs_ft를 그대로 둔다. 내부 측정이고 출시물에 들어가지 않기 때문이다.
- 2단계, 실제 파이프라인 조합(코드 변경 없음, `cli.py --models` 사용):
  `--models "vocals_mel_band_roformer.ckpt,UVR-MDX-NET-Inst_HQ_4.onnx"`로 최종 MR을 만들고, 현재 조합의 최종 MR과 나란히 둔다. 출력은 `engine/out/license_trial/<곡>/`에 둔다(커밋 안 함).
- 대표 청취 시각: 실행 후 각 곡의 합창 구간 시작 mm:ss와 유봉의 기존 끊김 다발 위치를 결과 문서에 적는다(현재는 분리를 돌리지 않아 시각을 정하지 못했다).
- 판정 기준: (1) 합창 구간 반주가 현재보다 얇아지지 않는다, (2) 보컬 누출(반목표 A2)이 늘지 않는다, (3) 처리 시간이 현재(분리 354초)보다 길지 않다. 통과하면 `DEFAULT_MODELS` 교체, MODELS.md 라이선스 표 갱신, 크레딧 문구(UVR, Kimberley Jensen) 갱신.
- 걸리는 시간 예상: GPU 분리는 곡당 모델별 3~4분이다. 6곡 × 4모델이면 약 1.5시간이다. 워커를 멈출 수 있는 시간대에 돌린다. 12-10 QA 전에는 엔진 코드를 바꾸지 않는다(감사 지적). 실험 스크립트 실행만 한다.

## 7. 다음 제안
- 대표 결정 필요:
  (a) 1순위 조합으로 청취 실험을 진행할지, 언제 할지(워커 중단 시간).
  (b) Gaudio API 약관 확인과 무료 크레딧·견적 문의를 진행할지.
  (c) 법무팀에 "MIT 표기 모델이라도 학습 데이터가 미공개인 위험"을 어디까지 받아들일지 검토를 요청할지.
- 채택 시 할 일: 채택 당시 HF 카드·README의 커밋 해시, 날짜, 원문을 `engine/MODELS.md`에 박제한다(라이선스가 나중에 바뀌는 경우 대비). 가중치 SHA-256도 함께 적는다(Kim `87201f4d31afb5bc79993230fc49446918425574db48c01c405e44f365c7559e`).

## 청취 실험 실행 결과 (2026-12-03 01:17~01:25, 대표 승인)
- 조합 B = `vocals_mel_band_roformer.ckpt` + `UVR-MDX-NET-Inst_HQ_4.onnx` (cli.py `--models`, 코드 변경 없음). ONNX 모델은 이 PC에서 문제없이 돌았다.
- 처리 시간(잔여 스캔 포함 전체): 낡은 침대 4:32곡 **117.5초**(지금 조합은 워커 실측 639초), Do You Hear 51.5초. 분리 자체가 32초로 지금 조합보다 훨씬 빠르다 → 속도 연구에도 큰 진전.
- 구간: 낡은 침대 47개/합창 23(지금 조합과 합창 수 같음), Do You Hear 19/11.
- 레미제라블 Epilogue #2는 두 조합 모두 보컬 구간 0개 → 이 트랙은 반주(MR) 트랙으로 보여 비교에서 뺐다.
- 청취 파일(대표에게 앱으로 전송): A 지금 모델 / B 새 모델 / C Gaudio, 낡은 침대와 Do You Hear 각 3개. 원본 위치 `engine/out/license_trial/<곡>/new/`, `engine/out/phase0/<곡>/final_s1.0_avg/`.
- 대표 청취 판정 대기. B가 A 이상이면 `DEFAULT_MODELS` 교체 → 테스트 → 워커 재시작, MODELS.md와 화면 출처 표기 갱신.

# 분리 모델 기록

모델 목록과 SDR은 설치된 audio-separator 0.48.0의 `--list_models` 기준이다. 모델 파일은 `engine/models/`에 받으며 커밋하지 않는다.
SDR은 목록이 보고하는 값이며 곡 품질 판정이 아니다(Task 9 청취로 판정).

| 파일 | 구조 | 역할 | 목록 SDR | 출처 | 라이선스 | 상업 이용 |
|---|---|---|---|---|---|---|
| `model_bs_roformer_ep_317_sdr_12.9755.ckpt` | BS-RoFormer (MDXC) | 보컬/반주 (DEFAULT) | vocals 11.8 / inst 16.5 | Viperx BS-RoFormer (audio-separator 모델 목록) | unknown — verify before commercial launch | unknown — verify before commercial launch |
| `htdemucs_ft.yaml` | Demucs v4 (htdemucs_ft) | 4-stem, 반주 = drums+bass+other (DEFAULT) | vocals 10.8 / drums 10.0 / bass 12.0 | Meta `facebookresearch/demucs` | MIT (demucs 저장소 코드 라이선스. 가중치도 같은 저장소 배포이나 출시 전 재확인) | 가능으로 알려짐, 출시 전 재확인 |
| `mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt` | Mel-RoFormer (MDXC) | karaoke 비교 후보 (DEFAULT 아님) | vocals 8.4 / inst 14.7 | aufr33 + Viperx (audio-separator 모델 목록) | unknown — verify before commercial launch | unknown — verify before commercial launch |

## 현재 사용 모델 (2026-12-03 교체)
- `vocals_mel_band_roformer.ckpt` (Kim Mel-Band RoFormer, MIT) + `UVR-MDX-NET-Inst_HQ_4.onnx` (UVR MDX-Net, MIT, UVR 크레딧 요청).
- 대표 청취 판정(2026-12-03): 세 후보(지금/새 조합/Gaudio)가 대체로 비슷. 4분경 반주가 작아지고 보컬이 커지는 "떠나~" 구간은 새 조합이 매우 좋음. 55초경 원음에 없는 소리(원숭이 소리 같은 잡음)는 셋 다 남음 → 연구 과제.
- 속도: 낡은 침대 639초 → 118초. 근거 `docs/company/research/2026-12-03-licensed-models.md`.
- 화면 하단 출처 표기: "UVR 커뮤니티, Kim Mel-Band RoFormer".
- 아래 표는 교체 전 모델(BS-RoFormer Viperx, htdemucs_ft)의 기록이다.

## 악기 분리(Stem) 모델 (2026-12-06, Stem v1)
- `htdemucs.yaml` (Demucs v4 htdemucs, 4트랙 drums/bass/other/vocals). audio-separator 0.48.0 `model-checksums.json`에 있는 이름, 출력 파일 `input_(Drums)_htdemucs.wav` 형식. 상수 `mrengine.stems.STEM_MODEL` 하나만 바꾸면 교체된다.
- 용도: 확정된 복구 MR을 드럼·베이스·그 밖으로 나눈다. 모델의 other·vocals와 오차는 '그 밖'에 합쳐 드럼+베이스+그 밖 = 복구 MR을 정확히 맞춘다.
- 가중치 라이선스: **확인 중 — Beta(무료)만, 유료 전 결론**(코드는 MIT, 가중치 문구 없음. 위 htdemucs_ft와 같은 사정). 결제 오픈 전 교체 후보 비교는 todo.
- 스모크(RTX 3060, pop-choir 3:36): Stem 단계 31초(파이프라인 약 109초 → 140초), Stem 중 GPU 최대 할당 1.39GB(보컬 모델 2개 상주 0.86GB, 분리 단계 최대 1.97GB), 트랙 MP3 각 8.6MB. 트랙 합 − 복구 MR: MP3 전 -160.7 dB, MP3 3개를 다시 디코딩해 더하면 -37.0 dB(인코딩 오차). 모델 원 출력 합 오차는 -35.5 dB라 합 보정이 필요했다.

## 피아노·현악 트랙 모델 (2026-12-11, Stem v2)
- 구조: Kim Mel-Band RoFormer(MIT, `vocals_mel_band_roformer.yaml`)를 연구소가 미세조정. 가중치는 우리 것.
  - `models/stem_piano.pt` ← `research_ft/pno2/keep_12000.pt`(fp16, sha256 앞 7b4d23a3d5886ed6). 12-24 교체: pno1에서 팝 반주 피아노 렌더(POP909 MIT + Salamander Grand Piano V3 CC BY 3.0, `scripts/inst/prep_poppiano.py`)로 이어 학습, 악보 기준·누출 검사 모두 pno1 이상(`docs/company/research/2026-12-19-piano-transcription.md` 결과 5·6). 이전 pno1(`keep_24000`, 0473b4f862eb695c, 청취 r1 합격 12-10)은 `models/stem_piano_pno1.pt`로 백업 — 되돌릴 때 이 파일을 `stem_piano.pt`로 복사하고 워커 재시작.
  - `models/score_drums_adt1.pt` ← `out/research/score_drums/adt1/best.pt`(step 14000, sha256 앞 f1ea946b96abd813, 2.3MB). 12-27 Ladida Score 드럼 악보(`mrengine.score.drums`). 우리 CRNN을 Groove MIDI(CC BY 4.0)·Slakh2100 반주(CC BY 4.0)·MuseScore MS Basic 드럼 소리(MIT)로 학습, 분류별 문턱은 체크포인트 `thr`. 시험지 F1 0.899(분리 뒤). 없으면 악보 작업에서 드럼 악보만 실패로 건너뛴다. 다시 만드는 법: `scripts/drumbench/prep_adt.py` → `train_adt.py` (`docs/company/research/2026-12-26-drum-transcription.md`).
  - `models/stem_strings.pt` ← `research_ft/str5/step_14000.pt`(fp16, sha256 앞 90ee9018ce12fb41). 청취 r1(12-08), str6은 접음.
- 학습 데이터: 상업 사용 가능한 것만(Slakh2100·GuitarSet·Guitar-TECHS·EGFxSet CC BY 4.0, Musopen 퍼블릭 도메인, VocalSet CC BY 4.0, EnsembleSet, 피아노 pno2부터 POP909 MIT·Salamander Grand Piano V3 CC BY 3.0(Alexander Holm)). 출처·라이선스 원문 확인은 `docs/company/legal/2026-12-09-piano-guitar-license.md`. 평가 전용(비상업) PHENICX는 학습에 안 씀.
- 내보내기 `scripts/inst/export_stem_weights.py`. 파일이 없으면 워커는 Stem 4트랙으로 동작.
- 기타 트랙은 넣지 않음(12-10 대표 판정: 일렉 솔로 못 뽑음).

## 상업 이용 판단 (2026-12-02, 1차 출처만)
| 모델 | 확인한 1차 출처 | 문구 | 판단 |
|---|---|---|---|
| `htdemucs_ft.yaml` | github.com/facebookresearch/demucs README·LICENSE, huggingface.co/adefossez/HTDemucs-ft | README: "Demucs is released under the MIT license as found in the LICENSE file." LICENSE는 "this software and associated documentation files"만 다룸. HF 카드: "Weights for the `htdemucs_ft` pretrained model of Demucs ..." (라이선스 문구 없음). 저장소는 2025-01-01 보관(archived) | **불명** (코드는 MIT, 가중치 문구 없음) |
| `model_bs_roformer_ep_317_sdr_12.9755.ckpt` | github.com/TRvlvr/model_repo(README·릴리스, LICENSE 없음), nomadkaraoke/python-audio-separator LICENSE·README, Anjok07/ultimatevocalremovergui README | UVR README: "For all third-party application developers who wish to use our models, please honor the MIT license by providing credit to UVR and its developers." (UVR 자체 학습 모델에 대한 요청. viperx 모델은 언급 없음). TRvlvr 저장소에는 라이선스 문구 없음 | **불명** |
- 2차 출처(HF 미러)에는 MIT라는 말과 CC BY-NC라는 말이 섞여 있어 근거로 쓰지 않는다.
- 결정(대표, 2026-12-02 D1): 무료 Beta는 현재 모델 그대로. 결제 시작(Phase 2) 전에 확정하고, 안 되면 상업 가능 모델로 바꿔 재청취한다. 화면 하단에 UVR·Demucs 크레딧 표기를 4단계에서 넣는다.

## 선정 이유
- BS-RoFormer Viperx 1297: 목록의 RoFormer 중 SDR이 검증되어 있고(inst 16.5) 널리 쓰이는 표준 모델이다. Gabox/unwa 계열은 SDR이 "Unknown"이라 근거가 부족해 제외했다. (inst 16.1의 unwa Inst V2, 16.1의 InstVoc Duality는 후보로 남음.)
- htdemucs_ft: RoFormer와 구조가 달라 앙상블 다양성이 크고, 라이선스가 가장 명확하다.
- karaoke 계열: 합창·백보컬을 보컬로 보지 않을 가능성을 비교하려는 후보. Phase 0 DEFAULT_MODELS에는 넣지 않았다(Task 9에서 필요하면 추가).

## 실행 환경 메모
- 선정한 두 모델 모두 PyTorch(.ckpt/.yaml)라 CUDA(RTX 3060)에서 돈다. ONNX 모델은 쓰지 않았으므로 onnxruntime-gpu 동작은 검증하지 않았다(로그상 CUDAExecutionProvider는 보임).
- 상업 출시 전에 위 "unknown" 항목의 라이선스를 반드시 확인한다. 확인 전까지 해당 모델은 Phase 0 내부 비교용으로만 쓴다.

## Phase 0 측정 (Task 9, 3곡)
- `model_bs_roformer_ep_317_sdr_12.9755.ckpt`의 반주 출력은 3곡 중 2곡(#13, 낡은 침대)에서 사실상 `원곡 - 보컬`이다 (원곡-보컬-반주 잔차가 반주 대비 -70.8 / -70.5dB). 유봉에서는 -12.4dB로 정확히 그렇지는 않다. htdemucs_ft는 세 곡 모두 -12 ~ -20dB.
- 그래서 합창 복구의 재료 `|원곡 - 보컬|`이 반주 `|I|`와 거의 같아(합창 구간 차이 중앙값 -0.05 ~ -0.8dB), strength=1.0에서도 스펙트럼 복구가 합창 구간 반주를 0.0~0.5dB(중앙값)밖에 키우지 못한다. 두 모델이 서로 다르게 판단한 만큼만 채울 수 있다.
- min_mag 앙상블(보컬 추정을 더 작게 잡음)은 복구 여지가 약 2배지만 여전히 1dB 안팎이고 반주 자체가 얇아질 수 있다.
- 청취 판정 결과와 선택한 조합은 Task 9 Step 4(사용자 청취) 후에 여기에 적는다.

## 교체 후보 실험 (2026-11-25, `scripts/model_trial.py`)
1차 청취에서 라이브 음원(유봉)의 baseline이 뮤트처럼 끊겨, 같은 지표로 후보를 비교했다. 라이선스는 모두 unknown — verify before commercial launch.

| 파일 | 구조 | 목록 SDR | 끊김 수 (낡은 침대 / 유봉 / 새 #13) | 분리 시간 (4:34곡) |
|---|---|---|---|---|
| `model_bs_roformer_ep_317_sdr_12.9755.ckpt` (현재) | BS-RoFormer | inst 16.5 | 10 / 72 / 9 | 두 모델 합계 354초 |
| `htdemucs_ft.yaml` (현재) | Demucs v4 | - | 8 / 40 / 9 | (위 합계에 포함) |
| `melband_roformer_inst_v2.ckpt` | Mel-RoFormer (unwa) | inst 16.1 | 9 / 68 / 8 | 236초 |
| `melband_roformer_instvox_duality_v2.ckpt` | Mel-RoFormer (unwa) | inst 16.1 | 9 / 69 / 8 | 194초 |
| `MDX23C-8KFFT-InstVoc_HQ.ckpt` | MDX23C | inst 15.8 | 8 / 59 / 6 | 181초 |
| Gaudio Studio (비교 기준) | - | - | 9 / 25 / 4 | - |

- 어떤 후보도 라이브 끊김을 Gaudio 수준으로 줄이지 못했다. 현재 DEFAULT_MODELS는 유지한다.
- 끊김 = 0.1초 창에서 MR이 주변 2초 중앙값보다 12dB 이상 꺼지고 원곡은 3dB 이내인 곳. 결과표는 `out/phase0/model_trial.md`.

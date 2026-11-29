# E-PROD-08 — 신규 PC 합성 체크포인트 통합 검수
## 목적과 범위
실제 C v1 승인 checkpoint를 사용할 수 없는 신규 WSL2 PC. 기존 소스 103d13be...와 기존 private model SHA/admission은 불변. --integration-test를 명시적으로 선택하면 신규 PC에서 학습 없는 ResNet18 fixture 생성, 실제 torch.save/torch.load(weights_only=True)/strict state/CPU forward를 수행한다. 모든 학습 파라미터는 zero, running_var=1, classifier bias[1]=log(3); 실제 RGB는 전처리/forward 입력이지만 출력은 고정 UNSTABLE 약 .75. 학습 모델이나 안전 판정이 아니다. 비공개 체크포인트/데이터/사전학습 다운로드 없음. 생성 모델은 run별 별도 fixture 경로, TAR 외부. 실제 owner SHA 승인 코드 변경 없음. D test-only model identity, GUI 제목 및 경고, 수동 직원 승인, 전용 consent YES-E-INTEGRATION-TEST-GO. 동일 A/B 물리 게이트, RGB, 원본 stop, waits, UUID, clean exit. 전용 verdict E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS; 실제 private L3 NOT_RUN. No main merge.
## 환경 분류
설치 상태와 버전/receipt 기준, 신규/기존은 PC명이 아님. apt 누락이면 신규/부분 설치, C venv 없음이면 원본 설치기, 기존 정상은 재사용, 불일치 환경은 자동 덮어쓰지 않음. --run 기존 승인 private 모델만; --integration-test 합성 fixture만, 자동 전환 금지.
## 검수
L0 scope/consent 분리와 기존 regression; 실제 torch fixture forward 및 WSL2 full mission은 별도 검수 필요. CI double regression trigger may run shared path; it does not verify synthetic actual model. No claim of real model quality or L3.

환경 초기 분류 FRESH/PARTIAL/EXISTING_UNVERIFIED, 최종 검증 READY, 기존 C venv 계약 위반 DRIFT. Model availability independent. 신규 CPU fixture 전용 CI는 C exact CPU pins 설치 후 실제 checkpoint 저장/로드/두 RGB forward 및 기존 private/product loader 거부 검증을 수행. 현재 실제 결과 미확정.

## 실제 L0 결과 (2026-11-29)
- 기능 PIN 9868431c7e0c3e98efbc1cb2946d452152a46e3c. [E L0 46210497774](https://github.com/silverbjin/samsung_AXI/actions/runs/46210497774) 36 passed, 4 warnings, artifact 15289497617 sha256:523ccdb771365c8ada4234d8ad583c1c1c8b4433b07294b06df35fd3b9d105cc. [실제 CPU fixture 46210497840](https://github.com/silverbjin/samsung_AXI/actions/runs/46210497840) 1 passed, artifact 15290085404 sha256:427c61d53d9849883bce8447580432feb1e5c6aafadb478fb9035e220b87ed88. Exact C CPU pins (torch2.5.1+cpu, vision0.20.1+cpu, numpy1.26.4, Pillow10.2.0), actual .pt create/load + two 640x480 RGB forward tests, original Owner/private/general product loader refuses synthetic bytes. B adapter L0 46210378459 2 passed at a9bc13e674bb2df39e31b499e929ddbc4ba09abc. Actual shared-path regression [46210378475](https://github.com/silverbjin/samsung_AXI/actions/runs/46210378475) in progress at last query. Actual WSL2 synthetic full mission NOT_RUN; candidate only, previous accepted private runner PIN unchanged. No main merge.

## 통합 검수 후보 실행 명령
```bash
BOOT_PIN=9868431c7e0c3e98efbc1cb2946d452152a46e3c
curl -fsSLo "$HOME/smartdish_e_product_owner_bootstrap.sh" \\
  "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$BOOT_PIN/scripts/smartdish_e_product_owner_bootstrap.sh" \\
  && SMARTDISH_E_BOOTSTRAP_SHA="$BOOT_PIN" \\
  bash "$HOME/smartdish_e_product_owner_bootstrap.sh" --integration-test
```
누락 apt 패키지 설치 승인 YES-E-INSTALL-DEPS, 합성 시나리오 실행 승인 YES-E-INTEGRATION-TEST-GO. T03 / AI ON / 10/5 / 0/0 적용, 실제 RGB 및 고정 UNSTABLE 약 .75 확인. 직원 수동 승인(시뮬레이션의 물리 상태를 별도 확인), HOME COMPLETED. 기대 E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS 및 E_WSL2_SYNTHETIC_INTEGRATION_CANDIDATE_REVIEW_REQUIRED. 기존 모델이 없어도 로컬 fixture 자동 생성. 증거는 bootstrap/Owner TAR 및 SHA256, QA JSON. 실제 private model L3 승인 및 모델 성능 평가 아님. 실제 원본 확보 후 기존 --run으로 별도 인수.

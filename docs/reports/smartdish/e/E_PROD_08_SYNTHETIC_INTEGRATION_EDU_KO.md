# E-PROD-08 — 신규 PC 합성 체크포인트 통합 검수
## 목적과 범위
실제 C v1 승인 checkpoint를 사용할 수 없는 신규 WSL2 PC. 기존 소스 103d13be...와 기존 private model SHA/admission은 불변. --integration-test를 명시적으로 선택하면 신규 PC에서 학습 없는 ResNet18 fixture 생성, 실제 torch.save/torch.load(weights_only=True)/strict state/CPU forward를 수행한다. 모든 학습 파라미터는 zero, running_var=1, classifier bias[1]=log(3); 실제 RGB는 전처리/forward 입력이지만 출력은 고정 UNSTABLE 약 .75. 학습 모델이나 안전 판정이 아니다. 비공개 체크포인트/데이터/사전학습 다운로드 없음. 생성 모델은 run별 별도 fixture 경로, TAR 외부. 실제 owner SHA 승인 코드 변경 없음. D test-only model identity, GUI 제목 및 경고, 수동 직원 승인, 전용 consent YES-E-INTEGRATION-TEST-GO. 동일 A/B 물리 게이트, RGB, 원본 stop, waits, UUID, clean exit. 전용 verdict E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS; 실제 private L3 NOT_RUN. No main merge.
## 환경 분류
설치 상태와 버전/receipt 기준, 신규/기존은 PC명이 아님. apt 누락이면 신규/부분 설치, C venv 없음이면 원본 설치기, 기존 정상은 재사용, 불일치 환경은 자동 덮어쓰지 않음. --run 기존 승인 private 모델만; --integration-test 합성 fixture만, 자동 전환 금지.
## 검수
L0 scope/consent 분리와 기존 regression; 실제 torch fixture forward 및 WSL2 full mission은 별도 검수 필요. CI double regression trigger may run shared path; it does not verify synthetic actual model. No claim of real model quality or L3.

환경 초기 분류 FRESH/PARTIAL/EXISTING_UNVERIFIED, 최종 검증 READY, 기존 C venv 계약 위반 DRIFT. Model availability independent. 신규 CPU fixture 전용 CI는 C exact CPU pins 설치 후 실제 checkpoint 저장/로드/두 RGB forward 및 기존 private/product loader 거부 검증을 수행. 현재 실제 결과 미확정.

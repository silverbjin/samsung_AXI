# SmartDish E — DBG-33 CI L2 최종 검수 및 WSL2 합성 통합 인수 안내
## 1. 판정 및 실행 PIN
- E 통합 PR #66, 기능 PIN `09132345943ba1fdd4571dcd31fd3e4f19e00f68` (보고서 커밋 HEAD를 실행 PIN으로 사용하지 않는다).
- 실제 [Run 46270457995](https://github.com/silverbjin/samsung_AXI/actions/runs/46270457995) 종료 SUCCESS: prepare-runtime, actual cold 3/3, independent QA 3/3, aggregate gate 모두 성공. E L0 [46270457981](https://github.com/silverbjin/samsung_AXI/actions/runs/46270457981) 95 passed/4 warnings, B adapter L0 46270458067 PASS. 동일 SHA 전체 13 workflows SUCCESS (기존 Restaurant MVP 포함).
- 판정: E_SAME_SHA_THREE_COLD_RUNS_PASS / WSL2_SYNTHETIC_INTEGRATION_TEST_READY. 실제 private checkpoint 인수, 모델 성능, 실제 HW 검수는 NOT_RUN/HOLD. main 병합 금지.
## 2. 원본 증거 독립 최종 감사
실제 session ZIP 3개 및 독립 QA ZIP 3개, runtime proof ZIP 1개를 다운로드. ZIP SHA256은 GitHub digest 일치, session TAR sidecar 및 내부 index 정확한 집합과 109/109씩 총 327개 일치. QA JSON의 source/run/slot/verdict 및 TAR SHA 일치, 9 UUID 고유. Runtime proof 내 작은 manifest 대상 5/5 재해시. 1.338GB 이미지 자체는 이 감사에서 다시 받지 않았으며 CI의 실제 3개 runner 검증 및 aggregate 결과에 근거한다.
|Slot|Session Artifact|Session ZIP SHA256|TAR SHA256|Independent QA Artifact|
|---|---|---|---|---|
|1|15314441991|981073b8fa59434e78b1cbb36dda52e928aaae7fd6c6ffc7e4fce438677c6b64|6d7e84b04a649c3111718d8c3301dc7d53eb3db48d390d21fa7195cfefeb28b9|15314153261|
|2|15314183089|eebe7c88a24cd6e1717c75a9eaecbefdf74c08952405e9789b12f981c2e9f308|d99f6a33867e6c28fea893175cd4e3c60b2144817249e218728842f00262600f|15313619373|
|3|15313853759|99301521b58ef5c7b22f478b5869e7b51f1e18c7881a70178e077950e63072f8|35a76efc71285e50ad3d820c4e357f21ede1b54b8f9c54ab199dc59cb6c1f322|15314203309|
Runtime proof artifact 15314266139, runtime artifact 15314360745. Image ID sha256:076f456156c3e9e4f1ef8395521237b84c50b9c7bb73f767e2d2b009c1a34263; image archive sha256 1cbeb1e95c0441c6c8d7484a94727ad949c3bca00001bb47a870a581440d2805; packages SHA 4526a4aa0271eb9adc1bd5e367ee80fbfa2a4a8c76a1ec95db19329456f2c05c.
|Slot|초기 실제 정지 s|정합 최대 mm (100 이하)|여유 최소 mm (50 이상)|terminal 정지 최소 s (1 이상)|LOAD/UNLOAD s (각 20 이하)|pose gap ms (250 이하)|Lifecycle ACK|supervisor exit|
|---|---:|---:|---:|---:|---|---:|---|---|
|1|1.036423443|23.894|297.125|1.323609223|13.838/10.100|50|3/3|0 clean|
|2|1.015392717|30.063|297.125|1.315451866|12.552/9.367|50|3/3|0 clean|
|3|1.004728028|31.518|297.125|1.304562519|13.290/9.822|50|3/3|0 clean|
모든 slot의 E_SINGLE_WORLD_CI_DOUBLE_L2_PASS 및 E_INDEPENDENT_CI_DOUBLE_PHYSICAL_QA_PASS. 실제 물리 세 구간 HOME→T03→DISH_RETURN→HOME, 신규 RGB, C double, D 승인 흐름, 식기 3개 실제 적재/하역, 정지 및 종료 검수 통과. CI double은 실제 모델 실행이 아니다.
## 3. WSL2 사용자 인수 (합성 모델 전용)
PIN의 diagnostic wrapper, bootstrap, owner once, diagnostic bundle 및 ancestor를 확인했다. owner baseline 28dd5150b96ae842bebab1cd2ee1a3ce78cc4a33의 후손 (ahead 38, behind 0). --integration-test 모드는 bootstrap PIN과 실행 코드 PIN을 동일하게 사용한다. 과거 private --run 경로는 별도 구형 PIN을 사용하므로 이번 출고 대상이 아니다. C의 기존 검증된 Python3.12 CPU venv를 재사용하며 합성 ResNet18 fixture만 생성한다. 실제 모델 파일 불필요. GPU는 NVIDIA WSLg renderer 검사이며 PyTorch GPU 요구가 아니다. 일반 WSL2 Ubuntu 24.04 사용자 터미널, 다른 venv/conda 비활성화, Jazzy/Harmonic, GUI 기본.
```bash
PIN=09132345943ba1fdd4571dcd31fd3e4f19e00f68
curl -fsSLo "$HOME/smartdish_e_product_diagnostic_once.sh" \
  "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$PIN/scripts/smartdish_e_product_diagnostic_once.sh" \
  && SMARTDISH_E_DIAGNOSTIC_SHA="$PIN" SMARTDISH_E_EXPECT_GPU=NVIDIA \
  bash "$HOME/smartdish_e_product_diagnostic_once.sh"
```
누락 패키지 설치 승인 YES-E-INSTALL-DEPS (요청되는 경우). E_OWNER_PRODUCT_PREFLIGHT_PASS_NO_GOAL 확인 후 YES-E-INTEGRATION-TEST-GO. UI에서 AI ON, 임계값 두 값 0.00 적용/조회, T03 수거 시작, 실제 10초 대기 후 LOAD 및 신규 RGB, AI 합성 UNSTABLE/NEEDS_CONFIRMATION, 화면 및 상태 확인 후 안전할 때 직접 직원 승인, DISH_RETURN/5초 대기/UNLOAD/HOME 복귀 확인. 문제 발생 시 안전 취소, 강제 종료 회피. 완료/실패 모두 E_UNIFIED_DIAGNOSTICS 및 E_UNIFIED_DIAGNOSTICS_SHA256 두 파일 제출. 기대 마커 E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS, E_WSL2_SYNTHETIC_INTEGRATION_CANDIDATE_REVIEW_REQUIRED, E_UNIFIED_DIAGNOSTICS_PACKAGED. 파일 위치 $HOME/.local/state/smartdish-e-diagnostics/. 실제 사용자 WSL2 실행은 아직 미검수이며 시각 검수는 사용자 수행. 제출 증거 독립 검토 후 private 모델 실행 별도 출고 검토. main 병합은 사용자 승인 이후.
## 4. 교훈
패키지 설치 장애와 로봇 결함 분리, 동일 이미지와 독립 cold 실행을 구별, QA와 실행기의 시작점 계약을 실제 Odom 샘플로 일치시킨 것이 핵심. 전체 기준을 완화하지 않고 실제 세 세션 및 독립 QA 결과를 확정했다. 예약 검수는 비활성화 확인. 이후 사용자 증거가 다음 재개점이다.

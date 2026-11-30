# G06 Owner WSL2 인수 실행 가이드 — G05 고정 후보
G05 검수 PASS, 실제 Owner L3 NOT_RUN. 실행 PIN: `46face8766d32bbdb25edde067cc7fded7b5a790`. [최종 CI](https://github.com/silverbjin/samsung_AXI/actions/runs/46532843109). 아래 명령은 Windows 10/11 WSL2 Ubuntu 24.04 amd64, ROS 2 Jazzy, Gazebo Harmonic, 실제 GUI/TTY 및 사용자 직접 조작을 전제로 한다. 운영체제/GPU/시간 계통의 영구 변경 없음. 누락 패키지는 기존 명시 승인 절차 사용. private 모델을 다운로드·훈련·CI 업로드하지 않는다.
## 1. AI OFF 먼저 (실제 WSL2)
```bash
PIN=46face8766d32bbdb25edde067cc7fded7b5a790
FILE="$HOME/smartdish_e_product_owner_bootstrap.sh"
curl -fsSLo "$FILE" "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$PIN/scripts/smartdish_e_product_owner_bootstrap.sh" \
  && printf '%s  %s\n' '23ed3bb6adf3d99d1136f63f550aabdb8e04d7a000192b3715f9f0ab77427fa3' "$FILE" | sha256sum -c - \
  && SMARTDISH_E_BOOTSTRAP_SHA="$PIN" SMARTDISH_E_OWNER_RELEASE_SHA="$PIN" bash "$FILE" --off-test
```
- `YES-E-OFF-TEST-GO` 직접 입력, GUI에서 READY 후 T03 선택·식기 회수 시작. AI OFF 고정, LOAD 대기 10초 / UNLOAD 대기 5초. HOME→T03→DISH_RETURN→HOME.
- 실제 Gazebo/GUI, LOAD 및 UNLOAD, 최종 정지와 종료를 시각 확인. 정상 결과는 `E_OWNER_WSL2_AI_OFF_CANDIDATE_REVIEW_REQUIRED` 및 `OWNER_NOMINAL_ARCHIVE_QA_PASS_REVIEW_REQUIRED`; 자동 최종 인수 아님.
- 콘솔의 `E_OWNER_EVIDENCE`, `E_OWNER_QA_ARCHIVE`, `E_BOOTSTRAP_EVIDENCE` 경로와 해당 `.sha256` 원본을 보존·제출. 실패 원본도 보존. QA 결과가 없으면 실행 로그 및 bootstrap/actual archive를 먼저 분석.
## 2. Synthetic ON 및 Private ON
OFF 원본 검수가 끝나기 전 자동 진행하지 않는다. 동일 PIN 및 GUI, 호스트 common manifest를 대조한다. Synthetic은 --integration-test, 별도 YES-E-INTEGRATION-TEST-GO, 실제 SET/GET 0.00/0.00 및 RGB/직원 수동 승인. 실제 private는 --run, 별도 YES-E-PRODUCT-GO 및 기존 approved C v1 checkpoint SHA/권리/모델 provenance. 각각 독립 raw/B/shadow/manifest QA, actual visual review. Synthetic 모델 결과는 private AI 품질 승인 아님.
## 3. 인수 경계
G06은 실제 Owner 검수와 명시적 승인 후 종료. G05의 성공 SHA는 보존한다. 실패시 최초 원본/변경 영향에 따라 좁은 디버깅, 동일 가설 무조건 재실행 금지. PR #72/#66 및 main 병합은 기존 승인 계약 유지.

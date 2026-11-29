# E-PROD-DBG-09 — 신규 WSL2 Manager 조회 재시도 및 GPU 확인
## 원본 증거
DESKTOP-4B51LPI, source 9868431c7e0c3e98efbc1cb2946d452152a46e3c, --integration-test. 사용자 bootstrap TAR 및 a04-live TAR SHA256 재검증 일치. 8개 lifecycle 모두 active; navigation is_active TIMEOUT 8.043894615s, manage_service_ready true. 종료 직전 동일 is_active RESPONSE true 0.004911856s, SHUTDOWN 3/3 ACK, Goal 0, supervisor exit1 clean true. 최초 실패 MANAGER_STARTUP_RESPONSE_NOT_READY. DDS/서버 콜백 지연 원인은 미확정.
## 수정
E product_session만 읽기 전용 is_active 최대3회, 각 8초 이하/총 24초 probe budget per manager, 모든 attempt/elapsed 보존. 실제 응답 true + manage service ready 요구 유지. guard spin으로 NO_GOAL 안전 조건과 physics callback check 유지, 이후 개별 GetState active 및 stop 재검증. A 단독 기존 1회 정책 보존, SHUTDOWN 재시도 금지. 실제 moving clearance/registration/stop 및 C model admission 계약 변경 없음.
GPU: 기존 Intel renderer vs 현재 사용자 glxinfo D3D12 NVIDIA RTX2060 Max-Q, accelerated yes, GL4.6. optional SMARTDISH_E_EXPECT_GPU=NVIDIA (or Intel/AMD) checks actual GLX renderer and acceleration; bootstrap+synthetic runner evidence, no global settings modification. CPU torch unchanged. Private --run stays on prior immutable private owner PIN, this patch for synthetic test candidate.
## 별도 회귀 RED
Run 46210378475 a9bc13e674bb2df39e31b499e929ddbc4ba09abc, ZIP SHA256 73f93d80b2ebb254f34e417bb82ed3582eb5165fa4705a4cca406c0b0e552976, artifact15290107770 actual download. ACTUAL_MOVING_REGISTRATION in TO_RETURN, max 0.10345644808421424m (gate 0.10m), sim 79.1s, exact robot/map/odom stamps in last row. Cancel drained, nav quiescent, shutdown ACK3, pause true, launch exit0; subsequent supervisor wall timeout, archive partial evidence.progress only. Separate physical registration and post-failure processing cause not established. Do not widen threshold. Current fix targeted startup; this regression is not resolved and full integration remains HOLD.
## Test
Pure L0 positive/retry/timeout/inactive/exception/unsafe guard cases. Actual WSL2 and physical full path need separate evidence; no L3 claim.

## Actual L0 receipts and candidate command
- 功能 PIN `488b0a57f146be1f1c12336bd556e285ba6406f9` (startup read-only retry and renderer check). Push [46213254875](https://github.com/silverbjin/samsung_AXI/actions/runs/46213254875) job141191467175 success 44 passed, 4 warnings; artifact 15290413181 sha256:9ed1a9e0f01a7fbb3fe0e6f4b6efbea403134b5cf8da0e488a66e4ddb4ae0a86. PR [46213259565](https://github.com/silverbjin/samsung_AXI/actions/runs/46213259565) job141191481033 success 44 passed, 4 warnings. Previous 36 + 8 new tests; shell syntax validation only, actual adapter switch not CI-tested. New full Gazebo L2 not executed at this PIN. No main merge.
```bash
BOOT_PIN=488b0a57f146be1f1c12336bd556e285ba6406f9
curl -fsSLo "$HOME/smartdish_e_product_owner_bootstrap.sh" \\
  "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$BOOT_PIN/scripts/smartdish_e_product_owner_bootstrap.sh" \\
  && SMARTDISH_E_BOOTSTRAP_SHA="$BOOT_PIN" \\
  SMARTDISH_E_EXPECT_GPU=NVIDIA \\
  bash "$HOME/smartdish_e_product_owner_bootstrap.sh" --integration-test
```
기존 ~/.bashrc GPU 설정 재사용. 모델/환경 재사용 정책 유지, 별도 학습 불필요. --integration-test 새 PIN만 적용. 사용자 동의 YES-E-INTEGRATION-TEST-GO, T03 AI ON, 10/5, 0/0, 시뮬레이션 물리 상태 직접 확인 후 수동 승인. 성공/실패 모두 E_BOOTSTRAP_EVIDENCE 및 E_OWNER_EVIDENCE TAR + SHA sidecar, 성공 시 QA JSON. manager_startup attempts/postcheck_states 증거, renderer.log/host.txt. 별도 moving registration regression remains unresolved; do not present candidate as final acceptance.

# QW06 — 실제 주행 기록 기반 제어 프로파일 최적화 후보
QW02 RED archive 원본 SHA 확인: motion_pose 7b44fe28f7ccb4d563740709a0bf0352a8f1f3d510145448b28635845a0b5c44, nav events 07eef4fde53ca3be36c87df61c06a8710753554cb19379c18eab284cef545883, raw odom fd16c15d55b71d705a2bc9de18b34f1855539dc3e9b087bb292a6632ea9d9323, evidence c673e5c39239da6830558c259c07008db63f83cbd002af5c5c79acff7de7cc80, live_nav2 5bb3bf2bbc6fa75791fce7f1048312d8cd030386abd77db988e21fae3b3575a8. 직접 읽기 전용 분석 결과:
| Leg | rows | sim s | path m | median m/s | max m/s | >=.18 m/s |
|---|---:|---:|---:|---:|---:|---:|
| TO_TABLE | 863 | 43.10 | 5.34765 | .143802 | .157436 | 0 |
| TO_RETURN | 1340 | 66.95 | 6.97294 | .128592 | .162880 | 0 |
| TO_HOME | 1157 | 57.80 | 3.33203 | .058351 | .100476 | 0 |
Loaded clearance min .365952m, registration max .033207m. 진단 archive RED이므로 physical PASS로 해석 금지.
MPPI 56 steps x 2000 samples, dt .05s, iteration 1, DiffDrive; smoother 20Hz, max velocity .20/.60, acceleration .25/.60. 실제 속도 한계에 도달하지 않으므로 속도/가속도 상향을 우선하지 않는다. 독립 후보 batch_size 1500 (trajectory 샘플 수 25% 감소, 계산량/RTF 감소율 보장 아님). 기존 모델 horizon, noise, QoS, controller/smoother caps, collision monitor, safety thresholds 그대로. Offline generator는 원본 archive hashes 및 3 UUID 성공/STOP 확인, 모든 다른 YAML 값 exact equality, 새로운 출력에만 기록. 후보는 전체 미션 파라미터 한 요인, loaded 구간 별도 측정 필요. 동적 loaded-only override 또는 실제 motion 적용은 아직 하지 않음. 실제 RTF 및 안전 독립 QA 이전에는 제품에 반영하지 않는다. 단위 테스트 및 순차 orchestration 등록 예정.

# SmartDish E S8_4 → G02 재개 인계문서 (2026-11-30 KST)
## 1. 재개 기준
- 저장소: silverbjin/samsung_AXI; 독립 브랜치: feat/smartdish-e-architecture-refactor; Draft PR [#72](https://github.com/silverbjin/samsung_AXI/pull/72) (open, unmerged).
- 상위: integration/smartdish-product-recovery, Draft PR [#66](https://github.com/silverbjin/samsung_AXI/pull/66), base ce5c5b2b9cd7f17a8bb5601bce4a531c829b0b8b. 사용자 승인 전 main 병합 금지.
- 원격 확인 HEAD a7d3aa25f01ad15b061bf626ad2991cbc5a496ee. 마지막 기능 PIN 4cfc85be38efbb68dff22e6d64b98e2d88ec29cd. HEAD는 보고서와 상태 ledger 변경만 포함.
- 권위 문서: [개발명세](https://github.com/silverbjin/samsung_AXI/blob/a7d3aa25f01ad15b061bf626ad2991cbc5a496ee/docs/plans/product_recovery/architecture/SMARTDISH_ARCHITECTURE_DEVELOPMENT_SPEC_KO.md), [상태 ledger](https://github.com/silverbjin/samsung_AXI/blob/a7d3aa25f01ad15b061bf626ad2991cbc5a496ee/docs/reports/smartdish/e/architecture/ARCH_DEVELOPMENT_STATE.json). 같은 디렉터리의 TOBE, ADR, component/fault/traceability 계약 및 G02 보고서 필독.
## 2. 보존할 검수
- G00 SOURCE_AUDIT_AND_HISTORICAL_ARCHIVE_INTEGRITY_PASS_OWNER_RAW_AND_LEGACY_CONFIG_LIMITED; G01 DESIGN_CANDIDATE. 미검증 항목을 PASS로 승격하지 않는다.
- 정상 Product Session PIN 6414ba1d11b0cd1689b0fe44da1cab7216f9aeac, Run 46411760481: 실제 3개 leg, 독립 B QA, raw DDS/UUID/receipt/TF/heartbeat/archive 성공(이전 기록); synthetic scope, private 모델 인수 아님.
- 실제 observer loss Run46385551217: exact UUID cancel, raw zero dwell 1.454490642s/31 samples, 기존 guard 정상, expected-negative. 제품 정상 PASS 아님.
- 미발송 요청 실패 종료 PIN 5093c59928f6: exact WITHDRAW, 최초 fault 보존, parent/child IDLE; 발송되지 않은 요청에 UUID/STOP ACK 생성 금지.
- 실제 stationary CM negative [Run46416114592](https://github.com/silverbjin/samsung_AXI/actions/runs/46416114592), source 4cfc85be38efbb68dff22e6d64b98e2d88ec29cd, actual job141839109366/QA141841480866 PASS. ZIP15376239099 digest b26fee829110cd1e8fab236c50e725f8808e7e4d7a8ad80af7bfbd0b0385f7e5; QA15378135425 digest 8a5a8ebbc0e91f9943190446f8c469a16296d6901a1dfc7bf3652b9eeb00c8cd; TAR dc8f90900792a3608e43e867483aeac3ea747325c697b7f4f1b3671949804a8d, 130 indexed files (이전 보고서 검증). actual CM state=2, old inactive observed, zero Goal, 1.873888583s/33 samples, exact withdraw. Moving safety equivalence 아님.
- DDS input 15 cases, actual Action fixture 및 nominal accepted-bound 7401 snapshots/3701 heartbeats 기록 보존. 상세 [scope reaudit](https://github.com/silverbjin/samsung_AXI/blob/a7d3aa25f01ad15b061bf626ad2991cbc5a496ee/docs/reports/smartdish/e/architecture/ARCH_G02_05_SAFETY_EVIDENCE_SCOPE_REAUDIT_EDU_KO.md).
## 3. 정확한 미완료 경계
G02 상태 G02_05_06_ACTUAL_STATIONARY_CM_NEGATIVE_AND_CLOSURE_PASS_MOVING_HAZARDS_PENDING. G02-05 주행 중 위험 동등성: CM inactive, scan/odom stale, clock reverse, unexpected contact, clearance, tilt, loaded dish displacement, velocity, TF/registration, invalid odom/pose. 기존 DDS predicate와 실제 물리 위험을 구분한다. 기존 Witness/sample/end와 live guard를 유지한다. 관측기 loss 성공을 전체 동등성으로 일반화하지 않는다.
G02-06 기록 장애 격리: historical TF join/queue/disk/writer 고장 시 독립 최신 guard, 원인 분류, 증거 무결성 및 제어 계약 유지 검증. G02-07 공통 Core: OFF/ON이 공통 world/robot/map/CM/센서/안전/관측/물리 실행 경로를 재사용하도록 구현과 검수. G02 완료 이전 G03 금지.
## 4. CI 최신 감사
HEAD a7d3aa25f... E recovery L0 Run46417326603 PASS. E AI Run46417326614 및 A Nav Run46417326586 L0 PASS, L1 failed at dependency setup. 실제 job logs 141843590761/141843484469: mirrors.edge.kernel.org HTTPS timeout, apt exit100; 제품 코드 실패로 분류하지 않는다. 같은 source의 실패 job 재시도, 새로운 원인 없이 무한 반복 금지. A+D Run46417326553 및 legacy Run46417326636 조회 시 in_progress; 이전 source 3602f4c4... A/Nav 및 A+D PASS, legacy L0 PASS/L2 cancelled.
## 5. 실행 정책
1. PR HEAD 및 ledger 재확인 후 동일 SHA/Run 기반 실패 로그와 artifact 확인. 인프라 실패와 제품 기능 실패 분리.
2. G02-05 실제 negative를 CI 격리 world에서 하나의 원인씩 검증; 기존 guard 변경/우회 금지. 측정상 실제 위험과 synthetic DDS injection을 엄격히 구분. 위험한 실제 로봇 명령 사용 금지.
3. 실제 accepted request/UUID, original raw source/run, 최초 fault, 실제 terminal CANCELED, 정지 연속 증거, 추가 Goal/transfer/capture 금지, Lifecycle ACK 및 clean exit, ZIP/TAR SHA256 및 내부 manifest 검증. 정지 임계값 등 기존 계약 유지. 시간 허용값만 늘리는 디버깅 금지.
4. 각 변경과 RED/GREEN 보고서를 독립 브랜치에 커밋. 새 가설이 있을 때만 실제 mission 재실행. 실패를 PASS로 기록하지 않는다.
5. 기록 격리 및 공통 Core 완료와 기존 회귀 성공을 모두 확인할 때만 G02 PASS. 사용자 WSL2 인수/Private 모델/ main merge는 별도 승인 경계. G03~G06은 후속 단계.
## 6. 이번 인계의 검증 경계
이 문서는 현재 원격 PR, 최신 commit diff, 실제 두 failed job 로그, 기존 ledger/보고서를 대조했다. 이전 artifact의 재다운로드는 이번 인계에서 수행하지 않았으며 기존 검증 기록을 인용했다. 본 문서 자체는 기능 PASS를 추가하지 않는다.

## 7. 인계 작성 중 발견한 선행 변경과 실제 재개
인계 커밋 8191fd153a5368ba3c43e33b36fb565bfa25d65e의 직전 부모는 f3d1cd8d777437f58cde3f00aa550653664c4a3b이다. 초기 원격 조회 a7d3aa25f 이후 실제 loaded-dish negative 후보가 추가되었음을 ancestry 및 diff로 확인했다. 중복 구현하지 않는다. [G02-05-07 보고서](https://github.com/silverbjin/samsung_AXI/blob/f3d1cd8d777437f58cde3f00aa550653664c4a3b/docs/reports/smartdish/e/architecture/ARCH_G02_05_07_DISH_NEGATIVE_EDU_KO.md).
Focused Run [46417969408](https://github.com/silverbjin/samsung_AXI/actions/runs/46417969408), job141845430576 SUCCESS. 실제 job log에서 dish probe 3/3 (exact entity/service, owner denied, invalid rejected) 및 기존 IPC 회귀 성공 확인. Artifact15378101985 GitHub digest c87fbf2621ad1d0ef9d24c6b5f425e9dcf9b856f41cca3df61b6c3e431083995 (이번에 bytes 독립 검증하지 않음). 기존 failed L1 run 46417326614/46417326586 동일 SHA failed job 재실행 요청 수락. 동일 위험 검수 중복 방지를 위해 기존 dish 후보의 단일 actual CI를 먼저 요청한다. 실제 source hash/run/ZIP/TAR와 물리 pose, old/new predicate 및 exact cancel/dwell, 종료를 확인하기 전 PASS 금지. Moving CM 후보 별도 구현은 중단했고 변경을 커밋하지 않았다. 다음 위험은 이 검수 결과에 따라 선정한다.


## 8. 사용자 승인 개발 정책 개정 (2026-11-30)
이전 인계의 순차 hazard actual 반복 지침은 v2 개발 명세와 Impact Card에 따른 변경 영향 중심 검수로 개정한다. 기존 제품 AI OFF 및 A/B/C/D 성공 자산을 재개발하지 않는다. 현재 dish actual Run46418573879의 종료 결과를 먼저 확보하고 필수 변경 영향에만 검수 범위를 적용한다. G02-06/07 완료 후 G03/G04는 common session OFF/ON의 필요한 실제 회귀, G05는 동등 증거 집계, G06은 별도 Owner 인수. 기존 안전 guard/threshold/strict B/Owner 승인/main HOLD 불변. 새 기능 PASS 없음.
개정 문서: [개발 명세](../../../../plans/product_recovery/architecture/SMARTDISH_ARCHITECTURE_DEVELOPMENT_SPEC_KO.md), [영향 검수 계약](../../../../plans/product_recovery/architecture/SMARTDISH_CHANGE_IMPACT_VERIFICATION_KO.md).

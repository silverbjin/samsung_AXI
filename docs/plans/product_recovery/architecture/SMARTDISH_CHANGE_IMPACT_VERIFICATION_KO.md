# SmartDish 변경 영향 검수 및 기존 성과 계승 계약 v3
적용: ARCH-G02~G06. 기존 common contract/acceptance scope를 변경하지 않는다.

## 1. 기준 성과 인벤토리 (계승 후보, 자동 PASS 아님)
| 자산/검수 범위 | 원 증거 | 제한 및 이후 사용 |
|---|---|---|
| S7 Legacy AI OFF, 실제 Owner | PR #44, cc66b66a16ffc8020498d973ebe31a5c4ca439e0; Owner efedaf38aca421bcdd3056584483b9a85f00ba8b; ARCH_G00_AS_IS_AUDIT_KO.md | Product Core와 다름; Legacy 기능/회귀 근거, 새 Product OFF 실제 물리 미션 대신 사용 금지 |
| A Product 실제 물리 3-leg/적재 | A 7d8bf9ec30f88c79ed1035b485a40aa3e7c3b688, Run45972717341, B 인계 문서 | A 물리 성공 범위; D/E 모드 및 B full-session PASS로 확대 금지 |
| D AI OFF/ON | 05_D_DEVELOPMENT_SPEC_KO.md, product_recovery_transport.py, 실제 D 검수 기록 | OFF FSM/ON 기능 재사용. 실제 integrated Product OFF evidence의 정확한 SHA/run은 착수 impact card에서 확인 |
| E Product ON CI double 실제 단일 월드 + B | 28dd5150b96ae842bebab1cd2ee1a3ce78cc4a33, Run46005659885, E_PROD_07_SINGLE_WORLD_L2_ACCEPTANCE_EDU_KO.md | 3 legs/LOAD/UNLOAD/stop/strict QA; private 아님 |
| E Product ON 실제 synthetic + independent QA | Run46348091315, verifier replay46351861557, ../07_E_ACCEPTANCE_SCOPE_KO.md | 원 archive/설정 범위; 3-cold mandatory 아님, per-session strict 필수 |
| B 기존 independent QA | B_PRODUCT_PHYSICAL_EVIDENCE_QA_E_HANDOFF_KO.md 및 E_PROD_07 보고서 | 기존 B standalone HOLD 보존, E 해당 실제 session PASS 별도 |
| G02 nominal accepted-bound safety | Run46380538535, 7401 snapshots/3701 heartbeat, ARCH_G02_05_SAFETY_EVIDENCE_SCOPE_REAUDIT_EDU_KO.md | nominal, 실제 모든 hazard 아님 |
| G02 actual DDS predicates / Action | Runs46373305201 / 46381304853 | DDS 15 cases / exact action fixture; 실제 Gazebo 물리 hazard 아님 |
| G02 observer-loss actual cancel | Run46385551217 | expected-negative, exact UUID/stop; 다른 위험 동등성 아님 |
| G02 stationary CM & withdrawal | Run46416114592, feature 4cfc85be38efbb68dff22e6d64b98e2d88ec29cd | zero Goal, actual inactive, withdrawal; moving CM 아님 |
| G02 dish focused / actual | Run46417969408 PASS; Run46418573879 조회 시 진행 중 | focused 3/3; actual outcome 미확정 |
| Owner private & model performance | E_PROD_08 보고서/원장 | HOLD; CI나 synthetic을 승격하지 않는다 |

위 목록은 기존 보고서의 검수 범위를 정리한 것으로 이번 문서 개정에서 원 archive 전체를 재다운로드하거나 제품 OFF/ON 전체 동일성을 검증하지 않았다. Product OFF 실제 성공을 존중하되 S7 legacy, A standalone, D fixture, E integrated evidence를 구분하고 원 SHA/run을 증거 원장에서 보완한다. 근거가 불명확한 세부 항목은 UNKNOWN으로 남긴다.

## 2. 영향 판정 및 증거 계승
1. immutable baseline source + run/attempt/job/artifact IDs + artifact ZIP/TAR digest/internal manifest + 판정/범위/환경/모드를 확보.
2. baseline→candidate diff (rename/deletion/transitive import/launch/installed package/build/workflow/versions 포함). 생성된 SDF/world/map/localization/BT/Nav2 params/CM/bridge/physics/TF/contact/observer/QA config의 original hashes, runtime argv 및 package origin 검토. DDS QoS, process/executor ownership, clocks/lease, call ordering, writer backpressure, timing-sensitive safety dependency도 영향에 포함. 소스 diff만으로 동일한 behavior 단정 금지.
3. 문서/보고서 변경이면 기능 영향 없는지 확인 후 DOC_ONLY. 소스/환경/구성 및 실행 경계 동일성 충분하면 UNCHANGED_PROVEN; 기존 PASS의 정확한 scope만 INHERITED_PASS. artifact가 없거나 hash/config/환경 미확정이면 UNKNOWN/HOLD. FAIL/HOLD/NOT_RUN은 계승해도 PASS가 되지 않는다.
4. CHANGED_LOCAL은 focused L0, transport/executor/contract 영향은 L1, 실제 controller/physics/graph/mission/evidence causality 영향은 targeted L2. Owner-specific 변경은 해당 L3. 독립 안전 판단 교체/활성화는 영향 predicate별 동등성 및 실제 취소·정지/물리 요구 증거와 별도 승인 필수.
5. 새 CI는 실행 중인 동일 scope run이 없고 새로운 검수 공백/가설이 있을 때만 시작. 이미 있는 적합한 raw 증거로 offline replay 가능하면 먼저 사용. 필수 actual evidence 공백은 fixture로 대신하지 않는다. 변경되지 않은 결과 재실행 금지; 상위 필수 실행/branch protection 예외 아님.

### Impact Card (요구사항 또는 세부 predicate별 필수)
| 필드 | 내용 |
|---|---|
| requirement_id / predicate | R1~R10 및 구체 계약 |
| baseline | source, mode, environment, run/attempt/job, artifact IDs/digests, result/scope, original report |
| candidate | immutable functional SHA, report HEAD, actual installed/launch/config manifest |
| dependency_diff | code paths, transitive deps, runtime config, timing/authority, 허용 정규화와 근거 |
| impact | DOC_ONLY / UNCHANGED_PROVEN / CHANGED_LOCAL / CHANGED_RUNTIME / UNKNOWN / FAILED |
| gate | INHERIT / REPLAY / L0 / L1 / L2 / L3 및 근거 (복수 가능) |
| evidence | 실제 관측/원본 hash/QA receipt/first fault/cleanup, 출처 링크 |
| outcome | INHERITED_PASS / NEW_PASS / FAIL / HOLD / NOT_RUN; 정확한 scope |
| residual / owner | 남은 검수, 담당, 승인 경계 |

## 3. 변경→최소 검수 매트릭스
| 변경 경계 | 최소 검수 및 재사용 |
|---|---|
| 문서만 | diff/정합성, 기존 기능 PIN 유지 |
| A 주행/전송/물리 코드 미변경 | 관련 의존성/설정 동일성 확인 시 기존 A PASS 계승 |
| E mode wiring 또는 D transition | mode L0/L1, 새 common session의 실제 OFF/ON L2와 strict B (G03/G04에서 각 1회, 이미 동등 증거면 계승) |
| Safety input/predicate/authority/lease | 영향 predicate L0/L1 및 요구 실제 negative/UUID cancel/raw stop, 기존 guard 유지 또는 검증·승인 후 대체 |
| Recorder/TF historical join/writer | loss/overflow/sticky fault replay, actual DDS/IPC 및 실제 safety/evidence 격리 필요한 경계, B rejects incomplete |
| C runtime/model/capture/threshold | 해당 unit/DDS/actual torch/RGB receipt, ON 실제 영향 회귀; OFF C 미실행 확인 |
| B adapter / 증거 schema | 기존 artifact replay + mode-specific missing/invalid negative; 새 session strict B 유지 |
| launch/config/installer/dependencies | source/installed origin/manifest, 영향 runtime actual regression, Owner 해당 L3 |
| Legacy | unchanged proof + 기존 적합 smoke; 영향을 받거나 근거 없으면 관련 regression |

## 4. 물리 안전과 모드 불변 조건
OFF와 ON의 공통 물리/제어·관측 경로는 동일하며 기존 안전 수치를 변경하지 않는다. 동일 source의 서로 다른 run에서 생성된 원본 byte hash와 명시적인 run path/identity 차이를 분리 기록한다. 증거 실패는 sticky FAIL/HOLD; required safety input loss/unknown은 fail-closed. exact accepted UUID/terminal/stop dwell/LOAD·UNLOAD IDs/실제 child exit 보존. 정상 per-session strict B를 삭제하거나 음성 시험 PASS를 정상 PASS로 바꾸지 않는다. 실제 물리 위반과 DDS synthetic predicate, 기존 guard와 새 candidate detection, pre-send와 moving은 구별한다. Additional physics research는 제품 필수 검수와 별도이며, 기존 요구 미충족을 연구로 이관해 면제할 수 없다.

## 5. 기준 변경 절차
새 safety authority 활성화, threshold/deadline 완화, 외부 모델 사용, Owner 환경 변경, branch 보호 변경, main 병합은 이번 정책으로 승인된 것이 아니다. 사용자 별도 승인 필요. 이미 PASS한 증거를 보존하고 전체 재검수의 이유가 명확할 때에만 실행한다.

## 6. G06-PERF 성능 영향 확장 (2026-12-01 Owner 승인)
기존 v2의 모든 요구 유지. [G06-PERF 개발 명세](SMARTDISH_G06_PERF_DEVELOPMENT_SPEC_KO.md)와 [관측/성능 계약](SMARTDISH_OBSERVATION_PERFORMANCE_CONTRACT_KO.md)을 추가 적용. 기존 기준·PASS/RED 삭제 금지. 각 Impact Card에 feature purpose, live safety dependency/authority, required evidence scope, profile, same-condition baseline/candidate env+config hashes, workload/phase, native/effective RTF, CPU/thread/PSI/GPU, DDS/queue/drop/bytes, control freshness, measurement overhead, before/after delta, budget/근거, functional/reliability/performance 개별 outcome 추가. 미계측 UNKNOWN, 성능 목표 >=0.80 참고이며 PERF-02 전 확정 hard gate 아님. 변경 영향에 따라 replay/L0/L1/targeted L2/L3; 정상 ACCEPT에서 required observer/guard 비활성화 금지, reduced experiment 진단 전용. 기존 수치/authority 변경은 별도 승인. 원본 full과 compact diagnostic 구분. G06-PERF 단계 원장과 결과 연계, 기존 상위 gate 보존.

## 2026-12-01 추가 Owner 지침 (기존 일률 금지 조항의 범위 한정 개정)
[환경별 Timing 및 C++ 정책](SMARTDISH_ENV_TIMING_CPP_POLICY_KO.md) 적용. CI 통과 확인된 대응 범위의 WSL2 wall execution budget 완화 및 성능 지표 진단화, C++ hot path 우선, 공개 issue 근거 조사. 기존 물리/증거/안전 의존 계약은 유지; CI RED/HOLD를 우회하지 않는다. 이번 후보의 수치와 실제 인수는 미검수.

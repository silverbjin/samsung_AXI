# Requirements to verification — v2 변경 영향 중심
원 R1~R10 및 상위 계약은 유지. 각 행을 SMARTDISH_CHANGE_IMPACT_VERIFICATION_KO.md Impact Card로 관리한다. 기존 증거 원 scope, candidate qualification, 남은 실제 증거를 분리한다.

| ID | requirement | source | 계승 및 영향 검수 |
|---|---|---|---|
| R1 | Legacy preserved | PR44 & legacy PIN | G05 unchanged proof + 적합 기존 smoke 계승; 변경/불명확하면 해당 regression |
| R2 | shared A Product core | product_runtime/product_navigation | G02-07 shared entry/ownership; G03/G04 실제 mode manifest exact config 비교, 영향 있는 runtime L2 |
| R3 | hazard + loss fail closed | Witness + common §4 | 기존 safety 증거를 predicate별 계승; 새 판단/권한/lease/identity/최신 입력 영향 L0/L1 및 필요한 실제 DDS/물리 negative와 exact terminal/stop. 기존 guard 승인 전 유지 |
| R4 | evidence isolation | session sample and PoseWindow | G02-06 replay/actual DDS·IPC 필요 경계, sticky FAIL/HOLD, no safety bypass |
| R5 | LOAD/UNLOAD physical IDs | ProductTransferController | 기존 A 기능 증거 계승; G03/G04 실제 common session receipt/raw ECM B strict |
| R6 | ON RGB and inference once | C/D common contract | C runtime/actual torch evidence 계승 조건 확인; 변경된 wiring 및 ON actual RGB/hash/single invocation, double labeled |
| R7 | staff approval and hard fail | D FSM | 기존 D 검수 계승, G04 ON actual UI; 변경 부정경로 G04/G05만. OFF C/capture/staff 없음 |
| R8 | independent B strict | B evidence QA and E adapter | 기존 B replay 재사용; mode adapter 영향 replay; G03/G04 실제 per-session 원 archive strict PASS |
| R9 | clean actual child exits | Owner RED report | G03/G04 실제 exit, G05 동일 후보 증거 집계; G06 actual Owner |
| R10 | immutable and installed provenance | E bootstrap | G05 candidate pinned proof, G06 actual L3 + explicit approval |

G00/G01 및 G02 기존 ledger 상태 유지. G03~G05 NOT_RUN, G06 HOLD. 이 표는 새 PASS를 생성하지 않는다. 필수 실제 검수 부족, source/runtime drift, UNKNOWN, RED는 HOLD. 07_E_ACCEPTANCE_SCOPE_KO.md에 따라 추가 반복 물리 연구와 제품 검수를 분리한다.

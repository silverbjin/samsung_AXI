# QW_TO_RETURN_PAYLOAD_PHYSICS_BOTTLENECK
## 사용자 결정 (2026-12-02)
현재 R08 Trigger BAAB 비교의 종료 증거 JOIN 후 QW 최우선 개발 단위로 실행한다. R08의 진단 효과 PASS/HOLD/FAIL을 명시하고 원본 보존; 미완료 비교를 성공으로 간주하지 않는다. 활성 Owner 실행 중 새 실험 금지.
## 고정 계약
640×480 tray, 모든 기존 제품 센서, 안전·물리·증거 계약, 3개 독립 동적 식기/마찰/질량, AI-OFF 진단과 AI-ON 최종 인수 분리. ECM 종료 문제 추가 개발 동결, RED 보존. Native CI timing 엄격, WSL2 비실시간 timing은 기존 승인된 예외만. 무료 Level 5/SentinelX, immutable PIN, 원장과 교육 보고서 매 cycle. 최종 RTF80 및 B QA/Owner 인수 별도.
## 실제 근거
B1 source 25ec874b54dd4428dcdc1ea6061be38146a01e3b, run 20261202T135132Z-1177450: TO_TABLE 59.2162%, TO_RETURN 33.7972%, TO_HOME 58.4195%, ALL_ACTIVE 45.8904%. CPU cores 평균 9.91/9.06/10.00. 적재·경로·관측 효과는 아직 confounded. A1 run 20261202T144034Z-1208411: 3/3 nav/STOP, 2/2 transfers, ECM loaded 67673 positive tray steps, 0 missing, known shutdown RED. Trigger 1 received frame vs baseline 1102, raw archive 비교 판정 전.
## 개발 순서
| Gate | 작업 | 산출물/판정 |
|---|---|---|
| P0 | 기존 B1/A1 및 이후 R08 원본의 Native stats/LOAD·UNLOAD sim+steady event, ECM 접촉 쌍/양성 지지, resource 및 thread 자료 JOIN. 5s/10s windows; transition 서비스 시간 별도; path/speed/clock confound 표기. | source/run/hash, 표본 수 및 경계, 각 window RTF/CPU per sim second/contact rates. 실제 기록 없으면 UNKNOWN; truncated ECM 행 임의 삭제·보간 금지. |
| P1 | 정지 동일 pose/world/render/센서에서 empty vs 3 dynamic dishes, STOP 유지. 진단 환경만. | BAAB, warmup 10 sim s 이후 각 ≥20 sim s, Native samples ≥80/window; repeat drift ≤3pp, effect ≥3pp; physics support 유지. |
| P2 | 짧은 동일 조건 독립 진단 fixture에서 physics solver와 observer overhead 분리. 읽기 전용 thread CPU/wait, per-step metrics 확보. 계측 자체 비용 대조. | 단일 변수 비교; 기존 제품 관측/안전 제거 금지. 진단에서 관측 비활성 시 product acceptance=false 및 모션 금지. |
| P3 | 동일 T03→DISH_RETURN 경로, empty/loaded 비교, 동일 Nav2 params/scene/clock, 독립 물리 안정성. | BAAB, same fingerprint, 각 80 samples, drift ≤3pp, effect ≥3pp; goal UUID/STOP/dynamic entities 증거. 진단 별도. |
| P4 | 입증된 병목만 단일 변경; 관측 queue/serialization/duplicate copies 먼저 평가; 물리 정확도 희생 금지. | native CI + WSL2 matched regression. RTF/안전/증거 동시 비교, RED rollback. |
| P5 | 실제 GUI AI-OFF 전체 미션 → 독립 QA → AI-ON Owner private model 인수. | 모든 legs 및 ALL_ACTIVE RTF80, 기존 물리·안전·기능 계약, B QA, 사용자 승인 전 merge 금지. |
## 진입 및 중단
R08 BAAB가 종료될 때까지 P1~P5 dispatch 금지. P0는 기존 종료 원본에 한해 읽기 전용 분석 가능하지만 우선 작업은 R08 JOIN. 신규 fault는 debug→verify 반복; 이미 성공한 arm은 같은 immutable runtime 및 independent reviewer 검증 후 재사용. 안전 위반/증거 유실은 fail-closed. 사용자 개입 필요 시 정확한 근거와 원샷 안내.

## 2026-12-03 사용자 계약 변경 — P3_ROUTE_ADMISSION_V2 (이전 NO_GOAL 종료 의존 조건에 우선)
- P3 진단 주행은 기존 Local NO_GOAL 정상 종료 PASS를 선행 조건으로 요구하지 않는다. 독립 JOIN된 실제 준비 상태 PASS와 원본 무결성, known post-readiness 종료 RED의 범위 확인 및 잔존 없음은 유지한다. 신규/불명확 장애, 준비 실패, 증거 손실은 차단한다.
- 실제 P3 arm은 별도 고정 PIN 진단 런타임, Native CI, Local exclusive lock·idle, 동일 세션 CM/Scan/Odom/Clock/STOP·UUID·물리 및 취소 계약을 충족해야 한다. AI OFF Gazebo GUI 한정, 실제 주행 진단 허용 정책이며 제품 인수 또는 임의 goal 권한이 아니다. 기존 제품 명령 경로를 우회하지 않는다.
- 제품 P5/Owner 정상 종료 PASS, B 독립 QA 및 RTF80 조건은 그대로 필수. 기존 ECM RED와 원본은 보존, 추가 종료 디버깅 동결. 진단 결과는 최종 제품 PASS로 승격 금지. CI → 동일 PIN Local → 독립 JOIN.

## 2026-12-03 사용자 결정 — P3 동결 및 P4 진입
- 정식 P3 3/4 JOIN, BAAB HOLD 및 두 B2 실패 원본을 그대로 보존한다. 추가 P3 재검수/종료 인프라 확장 동결. 범위 한정 증거 (최초 B2 effect 24.683033pp, drift 1.923296pp; 재검수 민감도 effect 22.298812pp)를 P4 후보 선택 근거로 사용한다. 정식 BAAB PASS로 승격하지 않는다.
- P4 첫 단일 요인은 기존 C++ Native Contact 투영의 Python 객체 중간 변환 제거. 원본 CDR, 순서/중복, 계측, Topic/QoS, 물리/STOP/제어 및 fault 기준 유지. 실제 원본 replay CPU·상태 동등성 및 Native CI 이후에만 실제 matched regression 진입. 측정 효과 미미하면 후보 동결하고 기존 후보 우선. P5/AI ON/main은 별도 승인.

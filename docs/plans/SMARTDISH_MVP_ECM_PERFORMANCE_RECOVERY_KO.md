# SmartDish MVP ECM 성능 개선 효과 복원 계획

## 목표와 범위

CI의 ECM OFF 개선 신호가 WSL2 GUI에서 재현되지 않은 이유를 기존 원본부터 조사합니다. Observer의 순회·직렬화·기록 비용과 물리 엔진 및 다른 프로세스의 비용을 분리한 뒤, 실제 WSL2 GUI의 동일 경로에서 개선을 확인합니다. 최종 후보는 AI OFF, MPPI 2000, 동적 식기 3개, 동일 World·로봇·제어·카메라 정책과 기존 STOP·UUID Cancel·안전 권한을 사용합니다. QA_FULL은 독립 물리 검증에 계속 사용합니다.

제품 시작점은 `f6bb70659a6061a437f7f5d3836afcad0427dd97`, 자동화 시작점은 `f450929d2d855a294e99847d41031395f3b7c7bc`입니다. ECM이 단일 활성 개발 목표입니다. I2의 `READY_MVP_I2_CANDIDATE_ADMISSION_IMPLEMENTATION`과 기존 I3 자산을 보존하고 신규 I2·I3 실제 적격성 검수는 일시 보류합니다.

## 단계별 검증

| 단계 | 수행 내역 | 다음 단계에 필요한 증거 |
|---|---|---|
| ECM-R00 | 기존 CI Artifact, WSL2 A/B Archive, Receipt 및 실행 PIN 검증 | 원본 해시·실행 ID·소스의 대응 |
| ECM-R01 | 실제 환경, 바이너리, 월드, 프로세스 및 센서/Bridge/Recorder 비교 | CI와 WSL2의 실행 아키텍처와 미계측 경계 |
| ECM-R02 | 기존 Goal UUID 구간에 CPU 및 I/O 샘플 결합 | PID·시작시간 기준의 서버/GUI/Owner/기타 비용 및 분류 한계 |
| ECM-R03 | Native 통계 누적 시간, Steady, DDS /clock을 같은 구간에서 비교 | 공식 지표 유지, 연속 구간과 주행 구간 합산의 차이 확인 |
| ECM-R04 | OFF 분기와 기존 실측 확인, 필요 시 저부하 누적 계측 | 상세 PostUpdate와 물리 엔진 비용을 구분할 수 있는 증거 및 계측 부담 |
| ECM-R05 | 기존 CI(P0)와 WSL2 통합(P3)을 재사용, P1 또는 P2에서 유력 요인 한 개만 분리할 검수 설계 | 확인된 원인 또는 가설을 기각할 관측값. 별도 진단 Admission 적용 |
| ECM-R06 | 원인이 확인된 경로를 최소 범위로 경량화 | 기존 안전·물리·증거 계약에 대한 변경 경계의 회귀 결과 |
| ECM-R07 | 적합한 기존 기준군과 새 후보를 WSL2 GUI에서 대조 | 같은 경로의 Native RTF, 정지, LOAD/UNLOAD 및 독립 안전·물리 증거 |
| ECM-R08 | 검증된 변경을 MVP_LIGHT_INTEGRATED에 통합하거나 근거를 남기고 다음 병목으로 전환 | 소스 구현, 계승, 프로파일 연결, 실제 활성화, 성능·안전 검증을 각각 판정 |

## 원본 재사용과 판정

- CI `47261093066`(ON), `47263276014`(OFF)와 WSL2 공통 PIN `846eb0055fb16d8eaebd6cbc913592fc24774e1e`의 `20261204T064200Z-306005`, `20261204T064200Z-306006`을 재사용합니다.
- TO_TABLE·TO_RETURN을 각각 판정합니다. 시작·종료 편차 ≤ 0.10 m, 최대 경로 편차 ≤ 0.25 m, 길이 편차 ≤ 5%, Native/Steady 비율 0.95~1.05를 적용합니다. +3%p는 반복 변동과 계측 비용을 고려하는 초기 선별 기준입니다. 기존 TO_HOME·ALL_ACTIVE 비교 HOLD와 Gazebo 종료 RED를 보존합니다.
- A_ON의 독립 B 물리 재생 178,331 step 및 적재 중 Positive Tray Support 68,125/68,125를 기준군 증거로 재사용합니다. 후보의 실제 안전과 물리 적격성은 해당 검수에서 판정합니다.
- Level 5의 기존 연결만 사용합니다. 중복 Claim·동일 Host 동시 실험을 막고 기존 `delegated-d.lock`, 승인 범위, 불변 SHA 및 단일 Local 실행 1,200초 한도를 적용합니다. 유료 대체 경로 금지와 현행 자동화 활성화 상태를 보존합니다.

원인 규명·개선 검수 또는 근거 있는 가설 기각과 후속 병목 결정 이후 I2 → I3 → I4 → I5 → I6 → G07 순으로 재개합니다. 근거와 단계별 판정은 `MVP_ECM_CI_WSL2_PERFORMANCE_RECOVERY_EDU_KO.md`에 기록합니다.

# R03 Product Runtime / QA Runtime 의존성 및 비용 Screen (보완 증거)

## 판정
기존 병행 R03 감사 6c972fad8f0b8d679dcee80cb44c9b3d2c6372ce의 결과와 R04 전이를 보존한다. R03-00/01 및 후보 선정 완료. 안전·원본 검수 유지 조건에서 충분한 고효율 신규 변경을 찾지 못했다. R03 런타임 확장 동결. P02 범위 한정 진단 기준 유지. 신규 제품 코드/CI/전체 주행 0회. R03-02~05 신규 후보 미채택으로 미수행(오프라인 비용 screen은 실제 Owner에서 수행). R01 RED 및 D04 HOLD, P05 미측정, RTF80 및 인수 HOLD 유지.

## 원본 및 의존성
P02 run 429, SHA 0e335e9fbf7b7ecb164ec4056cdcf6e567fdc783, 독립 검수 4a271cf0f70ef5dad9fae1b42265440c8b05d13c203d073ead067a4b12381b41. 기존 archive의 디스크 원본 10개를 SHA256SUMS와 대조(원본 tar 재추출/전체 재검수 아님). Native Recorder 478132/478132, drop0, spool 약 524MiB. /clock 185492, floor c000 185491(합계 77.59%), tray c025 71380. c000/c025 원본 JSONL 논리 594.23/107.97MB. ECM ticks 83.31MB. Safety history 5684행/66.46MB. raw JSONL 변환 및 TF 분석은 이미 종료 후 수행.

SessionShadow.startup_ready()는 recorder/tf children와 health 및 RAW/SAFETY pair를 요구한다. I3 admission detailed_ecm=True. Contact는 Witness, Native Safety 및 QA에 사용. Native stats는 RTF metric 필수. Perf thread samples/resource samples는 archive/attribution review에서 사용. 삭제/샘플링/새 권한 위임 금지. G03 compact, ECM OFF, P01 Contact는 기존 성능 증거 재사용. UI 이벤트, Offline TF 및 Native recorder 유지.

## 실제 비용
P02 process counter 전체 295.77s: Owner Python 374.95 CPU-s, Safety Python 194.31, Native recorder 137.58, Native ingress 101.63. 별도 thread counter 294.39s: Recorder main 91.30 CPU-s, DDS SHM 33.39, 다른 활성 thread 11.61; Safety main 168.67; Native ingress main 70.02, SHM 30.77. thread 명칭만으로 전체 함수별 비용을 확정하지 않는다.

| Screen | 실제 Owner 결과 | 판정 |
|---|---|---|
| 원본 Safety history gzip level1 | 논리 SHA 일치, 66.46MB 압축 CPU 0.22755s | 동결 |
| Recorder 기동 완료 후 marker exists 및 map update guard | 독립 C++ 478132회 모델, CPU 0.348432→0.000358s, wall 0.355927→0.000367s | 동결 |
| ResourceProbe | 164회 wall 중앙값 793.53ms, 합 123.31s; 병렬 측정시간이므로 절감 가능 wall 아님 | 인과 미확정, 유지 |
| Perf thread/GPU probe | 148회 합 wall26.35s, 기존 reviewer 소비 | 유지 |

두 screen은 유휴 실제 Owner의 CPU 비용 측정이며 실제 Gazebo 주행/후보 제품 검수가 아니다. C++ 모델은 모든 iteration에 marker와 map update를 적용한 단순 모델(실제 topic 비율/Executor spin count와 다름)이다. 약 0.58 CPU-s의 합계를 RTF 개선량으로 환산하지 않는다. P02에서 ALL_ACTIVE 62.38→80%에 필요한 동일 sim 작업 wall 약22.03% 단축과 비교할 때 이 변경을 위해 신규 전체 검수를 반복할 근거 부족. ResourceProbe의 overlapping wall을 직접 제거하면 RTF가 증가한다고 주장하지 않는다.

## 다음 단계
기존 R04 준비 상태 유지: I5_RTF80_R04_LOADED_SERVER_SINGLE_CHANGE_CANDIDATE_PREPARATION. 기존 P02/Bullet 실제 3구간 및 ODE/LCP/Contact 원본 우선 검색. 1ms step, 동적 식기 3개, 질량/마찰, STOP, CM, DDS, MPPI1500 및 카메라 정책 유지. 새로운 전체 주행은 정당한 변경 및 승인 후 1회씩. R01 기동 안전 게이트 통과 전 Goal 금지. 신규 DDS 확대 개발 금지. R04 구현은 이번 보완 검수 범위에 포함하지 않는다.

증거: docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_r03_runtime_qa_cost_screen_20261206.json, docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_r03_recorder_bookkeeping_screen.cpp.

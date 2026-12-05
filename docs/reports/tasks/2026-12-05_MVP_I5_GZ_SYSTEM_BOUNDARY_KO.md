# I5 — Gazebo Physics/Contact 시스템 경계 직접 계측

PIN 91011940d744b7aa567bc2f954668e8b7e3af5fa, SentinelX script_job_2abc7e76bd33445c9a6cfc650b6c5bee, 독립 reviewer script_job_aaa305161f0f4c369eef367d14d4a8e1. 실제 Gazebo Sim 8.15.0 Physics Update/Contact PreUpdate/PostUpdate 함수와 DART World step의 포함 시간 추적. 원본 제품 형상, 격리 headless, ROS bridge/외부 구독자 없음, 제품 GUI와 센서 render system 미실행. 각 2000 steps, 후반 1000 평균. C++ 실제 UpdateInfo ABI, 비가상 thunk와 함수 body를 중복 없이 계측. 모든 step의 iteration/sim time 및 physics-World 같은 thread 포함 시간 검증.

| CPU μs/step | Empty | Loaded |
|---|---:|---:|
| Physics::Update | 176.826 | 657.335 |
| DART World::step | 118.760 | 556.647 |
| Physics−World | 58.066 | 100.688 |
| Contact::PreUpdate | 1.061 | 1.172 |
| Contact::PostUpdate | 15.124 | 18.667 |

Contact PostUpdate는 Physics와 별도 thread에서 실행되므로 CPU를 단순 합산하여 wall 비용으로 취급하지 않는다. 해당 진단은 ROS bridge/실제 transport subscribers가 없는 lower-scope 관측이므로 제품 Contact 발행·CDR serialization 비용을 확정하지 못한다. Empty의 CPU>wall은 Physics 992/1000, Contact Post 973/1000이며 Loaded 0/1000. WSL clock 주의, 직접 시간 예산 비교/제품 효과 확정 HOLD. 적재 직접 지지 증거 HOLD(1000/0/0) 유지. 제품 설정 변경 및 GUI route 미실행.

Level5 Run 47482693191는 LCP/child 검수 증거 JOIN 후 기존 원본 기반 서버 예산 분석을 자동 실행·커밋. 47482819592의 동일 event 재전달은 JOIN/next 둘 다 DUPLICATE_NOOP. 원본 I3 TO_RETURN 실제 Wall 2.835ms/step, RTF80 예산 1.250ms. 단순 Solver 교체로 목표 달성 불가. 다음은 실제 구독자 유무에 따른 Contact 발행/serialization 경계 계측 및 CPU/MONOTONIC_RAW clock 비교, LCP 행렬 준비/impulse 경계 계측. 제품 RTF47.53% 및 인수 HOLD 유지. [증거](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_gz_system_boundary.json).

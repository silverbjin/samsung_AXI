# ECM 역순 진단 — 원본 JOIN 및 제품 개발 재개

- Source: `ee69e4c9ef5fa7bd3e52f2940d220fa4f280298d`, claim: `MVP_ECM_REVERSE_20261204_306021_306022`, SentinelX `job_e9cf9f612ed6`, job exit 0 (두 제품 arm은 exit 1), 972.96s.
- 원본 archive/sidecar/내부 SHA256 인덱스를 독립 확인: OFF 149/149, ON 150/150. Raw review 및 terminal receipt hash 일치. 기존 raw STOP 재생 결과 6/6, live guard 6/6, 실제 식기 3개 LOAD/UNLOAD ACK 및 UUID 6개 독립 확인. 신규 motion/STOP 재실행 없음.
- 정확한 생성 BT 경로만 치환한 원본 YAML 바이트 digest 동일, 나머지 fingerprint 동일. 101점 경로 비교: 모든 구간 시작/끝 <=0.10m, 최대 편차 <=0.25m, 길이 편차 <=5%.

| Native RTF | ECM ON | ECM OFF | OFF-ON pp |
|---|---:|---:|---:|
| TO_TABLE | 57.5592% | 61.9196% | 4.3604 |
| TO_RETURN | 34.3803% | 34.8397% | 0.4594 |
| TO_HOME | 59.5667% | 61.9029% | 2.3362 |
| ALL_ACTIVE | 46.3681% | 47.6909% | 1.3228 |

TO_RETURN Gazebo leader CPU: ON 77.58%, OFF 78.75%; runqueue wait ON 1.93%, OFF 1.74% (동일 PID/TID start ticks, 98.51/99.45% 구간 coverage). 해당 leader의 수치이며 전체 solver/스레드 비용을 의미하지 않는다. 이전 ON→OFF 비교의 효과 방향과 반대이며 reverse source는 baseline 846eb005 대비 +2 commits (scheduler probe 및 순서 계측 등 변경). 두 비교를 단일 동일 프로파일 인과 효과로 합산하지 않는다. 전체 +1.32pp 및 loaded +0.46pp로 우선 목표 대비 작고 이전 방향과 불일치: 추가 ECM 반복 PARK, 제품 승격 금지. 동일 historical 종료 RED `E_LAUNCH_CHILD_EXIT_UNPROVEN` 보존, 원인 미확정. B strict QA NOT_RUN, RTF80/인수 HOLD.

독립 검증 receipt: `docs/reports/smartdish/e/performance/evidence/mvp_ecm_reverse_20261204_306021_306022/watchdog_join.json`, SHA256 `e6e4777efb9dd873a86e8bafb961f5fb3a4f1e8cf244565d8dd2b1ac66fbddea`. 호스트 기존 lock free 확인 후 즉시 release; 새 dispatch 없음. 기존 controller 다음 단계 I2와 일치하도록 product next를 복귀한다. I2는 기존 baseline physical replay 및 정확한 YAML asset을 재사용하고, 실제 candidate admission/live batch/strict physical QA를 별도로 검증한다. 오케스트레이터 소스 수정 및 paid AI 없음. 이번 JOIN은 직접 watchdog 결과로 자동 repair cycle에 집계하지 않는다.

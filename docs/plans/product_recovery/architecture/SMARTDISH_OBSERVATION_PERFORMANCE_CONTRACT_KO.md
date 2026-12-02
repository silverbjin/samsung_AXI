# SmartDish 관측 프로파일 및 Performance Budget 계약 v1.0
상태: Owner 승인 개발 방향, 구현/수치 gate는 미확정. [G06-PERF 명세](SMARTDISH_G06_PERF_DEVELOPMENT_SPEC_KO.md) 우선 적용. 기존 safety/fault/acceptance 계약 변경 없음.

## 1. 공통 실행
하나의 immutable functional SHA, Product Core, safety authority, mode-aware E session/QA; AI OFF/ON 모드와 관측 profile은 직교. 프로파일별 별도 제품 코드/복제 브랜치 금지. 시작 시 mode/profile/effective config SHA, installed origin, world/physics/bridge/TF/Nav2/CM hashes, run ID, 필수 증거 schema/범위, acceptance eligibility를 receipt로 기록한다. 미지정 기존 Owner 인수는 ACCEPT와 동등한 기존 동작 유지; 미확인 프로파일/금지 조합은 시작 전 거절. 실행 중 자동 downgrade 금지.

| 기능 | DEV | PRODUCT | ACCEPT | FORENSIC |
|---|---|---|---|---|
| 기존 guard/CM/Nav2/FSM/물리·최신 안전 입력/health/preaccept/UUID/stop | 필수 | 필수 | 필수 | 필수 |
| safety-coupled DDS/TF/ECM/Contact 및 existing witness | 필수 | 필수 | 필수 | 필수 |
| 독립 raw DDS/ECM/contact/historical TF 증거 중 비안전 의존 부분 | 승인 범위만 선택 | 승인 범위만 선택 | strict B 필수 전량 | strict B + 필요 상세 |
| Resource monitor | 기존 저비용 | 기본 저비용 | 비교 가능 필수 | 상세 계측 |
| 추가 callback trace/디버그 샘플 | 변경 대상 | 기본 제외 | 필수 외 선택 | 집중 |
| B independent QA | 해당 범위 | 필수 계약에 따름 | per-session strict 필수 | 진단 및 인수 범위 명시 |
| provenance, fault receipts, clean shutdown | 필수 | 필수 | 필수 | 필수 |

이 표는 목표 설계이며 기능 생략 권한이 아니다. PERF-01에서 의존성 입증 전 모든 프로파일의 기존 실행 경로 보존. 현재 required original evidence를 줄이려면 상위 계약과 안전 영향 검토/승인 필요. ACCEPT 외에는 인수 PASS 불가; FORENSIC도 별도 ACCEPT 계약 전부 충족/명시적 admission 없이는 인수 아님. 모든 실행에서 evidence failure는 sticky FAIL/HOLD, unknown/required input loss는 fail-closed. 원본 raw schema/version, sequence, source/run, CDR exact hash, original stamps/receive steady, IDs, dropped/overflow/seal 상태 보존.

## 2. Performance Budget
정량 목표와 gate를 구분한다. Legacy RTF 80~90% (사용자 관측), >=0.80은 희망 회복 목표; 동일 Product 조건 baseline 확보 전 hard gate 아님. PERF-02에서 metric별 baseline, 목표, regression tolerance, sample window, 환경, 판정 및 근거를 원장에 기록하고 PERF-06 전 확정. 새 안전 threshold/timeout 제안은 별도 승인. 성능 목표 미달을 은폐하지 않고 HOLD 또는 사용자 범위 확정 요청.

| 지표 | 수집 및 비교 방법 | 판정 원칙 |
|---|---|---|
| Native Gazebo RTF | world stats 원본 sim/real time delta, pause/warm-up 분리, leg별 median/p10/min | baseline/목표 대비 비교; missing UNKNOWN |
| DDS effective RTF | /clock CDR sim delta / receive steady delta, epoch 및 지연 명시 | native와 분리, reset 별도 |
| CPU per process/thread | /proc cumulative ticks delta/steady, 100%=1 logical CPU; child PID start identity | recorder/TF/control/gz/rviz/bridge/total 각각 |
| CPU/IO PSI, cgroup | avg10 및 quota/throttle/RSS/cpu stat, median/p95 | 스케줄링/IO 원인 후보, 인과 단정 금지 |
| GPU | 지원되는 engine/util/memory sample 및 renderer origin | 미계측 UNKNOWN, glxinfo만으로 병목 배제 금지 |
| DDS/Contact/ECM | source rate와 receiver rate, sim-second/wall-second, count/bytes, exact CDR hashes | QoS/transport/source completeness 구분 |
| Queue | depth/capacity/high-water, enqueue/dequeue latency, overflow/drop | 정상 required local drops/overflow 0; publisher/DDS loss는 별도 입증 |
| Control timing | freshness/lease/callback max/p99, first fault, UUID/stop dwell | 기존 안전 계약 그대로 |
| Mission | leg sim/wall durations, LOAD/UNLOAD, stop, full completion | 세 leg+strict QA; timeout 완화 금지 |
| Evidence volume | raw and compressed bytes/sim-second, upload bytes, original retention | full 원본 유지, compact 별도 |

동일 환경/프로파일/모드/설정/적재 phase 기준 비교, 최소 충분 구간 및 계측 overhead 기록. 반복은 분산/가설 검증 필요 시에만; 3-cold 일괄 필수화 금지. CI와 Owner 분리, 실험 축 1개씩. no-motion/replay/fixture는 실제 미션 대체 불가. Performance 비교 카드의 필수 값이 미확정이면 UNKNOWN. Functional PASS, Reliability PASS, Performance PASS를 각각 기록; 어느 하나의 PASS도 다른 FAIL/HOLD를 덮지 않는다.

## 3. 실행/기록 최적화 원칙
기존 64KiB batching, LRU contact classification, lossless CDR/sequence/hash, sticky failure 재사용. 원본 수집 최소 필수 처리와 offline TF/statistics/압축/리포트 분리(현재 safety 의존 계산은 제외). 변경 전후 replay 결과 동등성 및 actual DDS 경계 검수. 원본 format 변경은 schema version, compatibility, B strict negative. 중복 토픽/센서 발행율 문제는 source semantics 및 독립 관측의 필요성 확인 후 개선; 임의 sampling 금지. Queue는 bounded, 무음 drop/overwrite 금지. fault 시 원래 cause/stop/identity와 archive completeness 분리 기록.

## 4. Evidence 전달
Full sealed raw archive는 Owner 로컬 보존, B strict/최종 인수에 사용. Compact upload는 오류·실행/성능/통계/해시·누락 목록; COMPACT_DIAGNOSTIC_NOT_ACCEPTANCE, original link/hash, 생성 실패 명시. 기본 compact 1개 안내, 필요한 원본만 추가 요청. full archive 원본 변경·삭제 금지. 후처리 단계 별도, runtime RTF 개선으로 계산하지 않는다.

## 2026-12-01 추가 Owner 지침 (기존 일률 금지 조항의 범위 한정 개정)
[환경별 Timing 및 C++ 정책](SMARTDISH_ENV_TIMING_CPP_POLICY_KO.md) 적용. CI 통과 확인된 대응 범위의 WSL2 wall execution budget 완화 및 성능 지표 진단화, C++ hot path 우선, 공개 issue 근거 조사. 기존 물리/증거/안전 의존 계약은 유지; CI RED/HOLD를 우회하지 않는다. 이번 후보의 수치와 실제 인수는 미검수.

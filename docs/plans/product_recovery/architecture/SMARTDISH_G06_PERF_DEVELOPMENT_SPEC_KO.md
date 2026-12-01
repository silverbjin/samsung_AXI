# SmartDish E — G06-PERF 개발 명세 v1.0 (Owner 승인)
- 승인일: 2026-12-01 KST. 승인 범위: 수정 로드맵 및 개발 관리 권고 채택. 안전 권한 변경/수치 완화/Owner 환경 변경/main 병합의 별도 승인 요구는 그대로 유지.
- 저장소: silverbjin/samsung_AXI. 작업 브랜치: feat/smartdish-e-observation-performance. 부모: feat/smartdish-e-architecture-refactor, seed e171058db9f754c659d026c075f29b93eb436b58. 상위 Draft PR #72 → #66 → main.
- 재개 지점: G06-PERF-01. 기존 G06-01 Owner OFF FAIL, 이후 synthetic/private ON HOLD. 이 명세는 계획 승인이지 구현/검수 PASS가 아니다.
- 상위 계약: [common](../00_COMMON_CONTRACT_KO.md), [acceptance scope](../07_E_ACCEPTANCE_SCOPE_KO.md), [ARCH 명세](SMARTDISH_ARCHITECTURE_DEVELOPMENT_SPEC_KO.md), [fault policy](SMARTDISH_FAULT_POLICY_KO.md), [impact v3](SMARTDISH_CHANGE_IMPACT_VERIFICATION_KO.md). 충돌 시 기존 더 엄격한 안전 및 인수 계약 우선.

## 1. 목표 및 범위
현재 Product Core, A/B/C/D, E Control/Observation/Verification, 기존 안전 guard와 독립 B 검수 능력을 유지하며 성능 회귀의 원인을 격리하고 손실 없는 최적화로 회복한다. Legacy로 소스 롤백하지 않는다. OFF/ON은 같은 소스/코어/관측 계약; AI 관련 차이만 허용. 검수 기능 제거로 인수를 통과시키지 않는다.
기존 80~90%는 사용자 관측의 참고치이며 80% 이상은 회복 목표이지 확정 gate가 아니다. 동일 제품 world/적재/GUI/host 조건의 계측으로 성능 예산을 결정한다. 기능·안전·성능 판정을 독립적으로 기록한다.
비범위: 신규 관측 플랫폼/대시보드/분산 서버, WSL2 clock/OS 연구, 모델 재학습, 추가 cold/stress 물리 연구, 유료 인프라. 임의 timeout/freshness/physics step/센서 rate/안전 threshold 완화 금지. 기능/계측 변경이 필요한 경우 원 요구·승인 경계 준수.

## 2. 불변 기준 및 근거
| 기준 | 식별자 | 범위 |
|---|---|---|
| Legacy OFF | efedaf38aca421bcdd3056584483b9a85f00ba8b | Owner 성공, RTF 80~90% 사용자 관측; Product 동일 조건 아님 |
| Product ON double | 28dd5150b96ae842bebab1cd2ee1a3ce78cc4a33 / Run46005659885 | L2 단일월드 + B; private 아님 |
| Product ON synthetic | Run46348091315 / replay46351861557 | 실제 synthetic + strict QA, 범위 계승 후보 |
| G02 timing GREEN / RED | 46369996646 / 46375197222 | TO_TABLE .531/.408, TO_RETURN .419/.285; 다른 runner 조건 |
| Owner OFF RED | 6841b481e7cbe2cc1afcc1cbada4e6d04c773c82 / 20261201T004411Z-4415 | 3개 적재 후 NAV_TIMEOUT, 전체 미션 FAIL |
| compact 도구 | 3d2c66f9c961f70a110762ffffa1608e7f65255e | 로컬 변환 PASS 보고, 원격 CI/연동 미완료 |
| 문서·도구 seed | e171058db9f754c659d026c075f29b93eb436b58 | 기능 PIN과 구분 |

Owner RED 기록: /clock 수신 기준 전체 .304, TO_TABLE .356, TO_RETURN .258; Recorder 113.4%, TF Observer 113.1% (논리 CPU 단위); CPU PSI some avg10 중앙값 25.1%, IO PSI 0%; DDS 334206건, c000/c025 약 90.9% JSONL bytes. 원본 ZIP 135560084 bytes, compact 222403 bytes. Native RTF·GPU 부하 원계측 미확보. 인과 확정 아님. [기존 분석](../../../reports/smartdish/e/E_G06_OWNER_OFF_RTF_REGRESSION_20261201_KO.md)의 무조건적인 기능 비활성화로 해석될 수 있는 실험 제안은 이 명세 §4의 안전 경계로 제한한다.

## 3. 개발 단위 (순차 실행)
각 단계의 시작 전 최신 HEAD/CI/원장과 변경 영향 카드 확인. 기존 코드·증거 재사용 우선. 아래 경로는 목표 산출물이며 실제 구현 파일은 PERF-01 인벤토리로 확정; 추측한 파일을 새로 복제하지 않는다. 보고서 경로 docs/reports/smartdish/e/performance/; 단계별 WHAT/WHY/HOW/TEST/RESULT/LIMITATION, 후보 SHA, CI/run/artifact, 전후 수치, 미해결 사항, 다음 단계 기록.

### G06-PERF-01 — 기능 인벤토리·의존성 감사 (읽기 전용 우선)
- 입력: seed, Owner RED PIN, 현재 실행 launch/argv 및 생성 설정, G02 보고서, R1~R10 및 fault/impact 계약.
- 실제 tracked tree와 transitive import/launch/설치 origin 비교(300-file API 제한 회피: 전체 tree와 관련 blob/commit 비교). Legacy는 비교만, Product baseline은 동일 기능 후보. 기능별 파일/함수/프로세스/스레드/토픽/QoS/주기/queue/원본 계약/health·motion 의존/검수 증거/소유자/실행 비용 및 미확정 등록.
- 대상: arch_recorder_node, arch_observation, historical TF, latest safety, health/preaccept/action, old Witness, contact/ECM, B adapter, resource, shutdown/provenance, compact. 기존 64KiB batching/LRU256/무손실 개선의 실제 설치 적용 확인.
- 완료: FEATURE_INVENTORY_KO.md + DEPENDENCY_MATRIX_KO.md + impact cards. 모든 필수 기능 분류, UNKNOWN은 제거 금지; 안전 의존성과 구체 프로파일 허용 범위 확인. 소스 롤백/제품 동작 변경 없음. L0 문서/정합성 검수.

### G06-PERF-02 — 성능 기준판 확립
- 동일 Product PIN/실행 설정에서 no-motion, 빈 트레이 주행, LOAD, 적재 주행, UNLOAD, 복귀를 구분하여 native world stats 및 /clock steady, CPU/threads/cgroup/PSI, GPU 실제 계측 가능 범위, DDS 발행·수신율/bytes/queue/drop, contact/ECM counts, 제어 freshness/latency 동시 기록. 기존 resource monitor 재사용. 각 계측의 자체 비용도 확인.
- 원래 RED archive replay로 파서 검증. same-host WSL2/GUI/RTX/ROS Jazzy/Gazebo Harmonic/world/physics/map/Nav2/CM/bridge/센서/식기/프로파일 hash 기록. legacy 결과는 별도 참고; 환경 차이 정규화로 PASS 주장 금지. CI 계측과 Owner 계측 구분.
- 완료: PERFORMANCE_BASELINE_KO.md, 기계 판독 baseline/manifest, 비교 가능 조건 및 유효 구간/누락 명시, performance budget 초안과 정량 근거. L0 replay, L1 계측/실제 DDS, 필요시 targeted L2/L3. 기존 원본으로 충족 가능한 검수 반복 금지. 실제 Owner 접근 불가 시 HOLD 표시, 최소 1회 SHA 고정 스크립트 요청.

### G06-PERF-03 — 손실 없는 Recorder 최적화
- 한 번에 한 가설: CDR base64/JSON/해시/압축 비용, duplicate processing, writer scheduling, Contact 발행과 실제 bridge 수신율 차이. 기존 batching/cache 재사용. Binary 또는 batch spool 후보는 exact original header/CDR/receive steady/seq/topic/phase/run/UUID와 QA schema 의미를 보존; 형식 변경은 버전/호환 adapter 명시.
- Offline replay에서 record-by-record CDR SHA, 순서/건수/누락/중복 및 B RED/GREEN 일치. 원본 불완전 시 sticky FAIL/HOLD. queue overflow, ENOSPC, child failure, interrupted finalize 및 hash mismatch negative. 실제 DDS/IPC transport 검수.
- 완료: 영향 범위 원본 동등성 100%, required loss/overflow=0인 정상 fixture/actual scope, 장애 판정 기존 동등성, 비교 가능한 동일 workload CPU/bytes/time 전후 실측 및 개선 근거. 실제 safety scheduling 영향 확인 후 targeted L2. 실패 시 해당 변경만 되돌리고 후보/증거 보존; 전체 아키텍처 롤백 금지.

### G06-PERF-04 — TF·물리 검수 최적화
- 현재 안전 TF/pose/contact/freshness 및 historical join의 경계 증명. 정확 timestamp/edge, existing authority/lease/identity, contact per-step 증거, clearance/tilt/dish/velocity/stop 불변. 오직 안전 경로와 무관함이 입증된 과거 재구성/통계만 offline 이동; 원본으로 deterministic replay. Current snapshot cache/중복 계산 최적화는 동일 결과 및 기한 증명.
- 기존 negative/nominal/replay 활용, 변경된 안전 판단/권한은 별도 승인 및 실제 UUID cancel/raw stop/해당 물리 negative. 이전 shadow PASS를 authority PASS로 승격 금지.
- 완료: SAFETY_EQUIVALENCE_KO.md, exact decision/inputs/fault precedence/required completeness 검증, timing 개선 실측. UNKNOWN/mixed는 기존 fail-closed 유지; unresolved required evidence HOLD.

### G06-PERF-05 — 프로파일 관리
- [Profile & Performance contract](SMARTDISH_OBSERVATION_PERFORMANCE_CONTRACT_KO.md) 구현. AI mode와 profile은 독립 축. 명시 profile, pinned effective config/manifest, safe default ACCEPT for owner acceptance. DEV/PRODUCT 경량 설정은 승인된 비필수 관측에만 적용. 현재 safety-coupled observer/health를 비활성화하지 않는다.
- L0 config/unknown/invalid profile rejection, L1 actual DDS/IPC, profile 전환 및 evidence scope negative; 동일 core/guard/mode manifest 대조. 실행 중 silent profile downgrade 금지. ACCEPT에서 필수 증거 missing/compact only -> FAIL/HOLD.
- 완료: PROFILE_CONTRACT 구현 및 negative PASS, 기존 acceptance runner 기본 계약 무손상. 새 프로파일을 제품 인수로 오인하지 않도록 UI/receipt/QA scope 명시.

### G06-PERF-06 — 영향 기반 통합 검수
- 후보 SHA 고정, feature/guard/evidence provenance 및 profile manifest 검토. Functional/Reliability/Performance 세 판정, R1~R10 impact v3 ledger. 변경된 공통 runtime에 대해 실제 L2 OFF 및 synthetic ON 각 필요한 1회 + strict B per-session (동등 증거만 계승). 기존 L0/L1/negative 및 실제 safety evidence는 영향에 따라 계승/보완.
- 정상 세 leg, LOAD/UNLOAD actual IDs, exact terminal+dwell, clean child exits, OFF C 미실행, ON fresh RGB/hash/single inference/staff approval. 안전 수치 불변. 성능 목표/budget은 PERF-02 근거, RTF·CPU·freshness·queue 모두 비교. 안전/기능 FAIL은 성능 개선으로 상쇄 불가.
- 완료: 필수 기능/신뢰성 PASS, 승인된 성능 기준 충족 또는 사용자에게 수치 및 한계를 보고해 범위 확정 전 HOLD. G05 candidate aggregate 갱신, 필수 CI 종료 확인; 원 archive/QA 입증. 유료 CI/AI API 추가 금지.

### G06-PERF-07 — 경량 진단 패키지 최종 통합
- 기존 scripts/smartdish_g06_compact.py 및 G06 wrapper 재사용. run/sha/exit/profile 정확 join, full local 원본 immutable/manifest SHA/CRC, compact에 fault/resource/native stats/clock bins/topic counts/config/receipt/omitted manifest. 성공/실패/중단 시 정확 scope로 생성; 원본 자동 삭제 금지. compact는 업로드 후처리로 runtime 개선과 분리.
- L0 real fixture + 실제 Owner RED archive replay(접근 가능 시), hash mismatch/partial/unknown/duplicate/CRC/interrupt negative, full QA 입력 대체 거부. CI 검증 및 wrapper 연동; one-shot immutable SHA + script hash + GUI 기본, 사용자에게 일반적으로 compact 1개만 요청.
- 완료: COMPACT_DIAGNOSTIC_NOT_ACCEPTANCE scope 강제, 로컬 full 경로/해시 출력, 원본 손실 0, 기존 full B QA 가능. 기존 222403-byte 사례는 참고치; upload budget은 증거 필수성 기반, 강제 잘라내기 금지.

### G06-PERF-08 — 기존 G06 인수 재개
- PERF-01~07 완료 및 G05 candidate 적합, 기존 #72/#66 draft. 동일 기능 SHA로 실제 Owner WSL2 GUI OFF -> synthetic ON -> private ON (별도 모델 admission/명시 승인). 실제 private checkpoint 및 hash/권리, 실제 approval/AI receipts, 독립 strict B, 시각 확인, clean exit, 성능 비교. OFF FAIL 시 ON HOLD. compact 먼저 확인하되 full 원본/strict QA 없으면 인수 HOLD.
- 완료: 기존 L3/사용자 명시 승인. main 병합은 별도 승인. 최종 원장·release manifest·교육 보고서. 성능만으로 제품 인수 인정하지 않는다.

## 4. 격리 실험과 안전 경계
정상 ACCEPT 미션에서 필수 guard/health/observer를 끄지 않는다. A/B는 원본 replay, microbenchmark, no-motion fixture 및 검증·승인된 제한 실행에서만; 실험용 reduced observation 결과는 PERF_DIAGNOSTIC_ONLY, 제품 인수 증거 아님. 안전 입력 loss/unknown/heartbeat stale은 기존 fail-closed. Evidence-only 오류는 별도 safety independence가 증명·승인되기 전 계속 기존 fail-closed, 이후에도 sticky QA FAIL/HOLD. 재시도는 새 가설·새 증거·영향 변경 있을 때만. 시간 늘리기/무한 retry/동일 full mission 반복 금지.

## 5. 관리 및 종료
[프로파일/성능 계약](SMARTDISH_OBSERVATION_PERFORMANCE_CONTRACT_KO.md), [impact v3](SMARTDISH_CHANGE_IMPACT_VERIFICATION_KO.md), [작업 원장](../../../reports/smartdish/e/performance/G06_PERF_LEDGER_KO.md) 사용. 기능 PIN vs 보고서 HEAD 분리; 브랜치 fast-forward/PR, force push 금지, 기존 SHA/RED/GREEN 기록 보존. 변경 단위마다 commit 및 교육용 보고서. GitHub CI는 종료와 artifact 실제 확인 후 상태 갱신, 중복 dispatch 금지, 무료 범위 유지. 기존 사용자 계약의 불명확 항목은 HOLD로 표기하고 임의 승인하지 않는다.

## 2026-12-01 추가 Owner 지침 (기존 일률 금지 조항의 범위 한정 개정)
[환경별 Timing 및 C++ 정책](SMARTDISH_ENV_TIMING_CPP_POLICY_KO.md) 적용. CI 통과 확인된 대응 범위의 WSL2 wall execution budget 완화 및 성능 지표 진단화, C++ hot path 우선, 공개 issue 근거 조사. 기존 물리/증거/안전 의존 계약은 유지; CI RED/HOLD를 우회하지 않는다. 이번 후보의 수치와 실제 인수는 미검수.

# RTF80 개발 단위별 성능 검수 및 SentinelX 활용 계약 (2026-12-02)

## 변경된 완료 조건
기능 CI/독립 QA와 실제 Owner 성능 검수는 서로 대체하지 않는다. RTF04~08 각 단계의 변경 전후 같은 PC에서 한 요소만 바꿔 측정하고, 개발 원장에 결과를 기록한다. 해당 단계의 전체 제품 RTF 개선이 입증되지 않았으면 FULL_PRODUCT_RTF=NOT_MEASURED 또는 HOLD로 명시한다. 진단이 부정적이더라도 원본을 보존하고 다음 개발 결정을 내린다. 안전, 물리 검수, 사용자 GUI 승인 및 RTF80 목표 조건은 그대로 유지한다. 비용 유발 AI/API/추가 호스트 금지.

## 측정
- Host DESKTOP-EDHHFAG, Ubuntu 24.04 WSL2, RTX3060 WSLg, 동일 GUI/ACCEPT, 단일 Gazebo 월드, AI OFF.
- 이전 단계 성공 PIN과 새 PIN 또는 동일 PIN의 두 opt-in 설정 비교. 소스 SHA, binary SHA, workload/world/config hashes, flags, package/renderer fingerprint, run IDs, archive hashes 보존.
- Native RTF = Δsim_time / ΔGazebo_real_time. ALL_ACTIVE, TO_TABLE, TO_RETURN, TO_HOME. Paused/reset, sample gap, clock disagreement fail-closed. DDS RTF는 별도 진단이며 Native와 혼합하지 않는다.
- RTF 개선량 percentage points = 100*(candidate-baseline); relative improvement = 100*(candidate/base-1). CPU time, process CPU, queue, drop, CDR hash, safety/physical QA, wall time, run variation 별도 기록.
- 반복 ABBA/교차 순서, 최소 2 trials per arm where practicable, median/range. 동일 PC에서 서로 다른 성능 실험의 동시 실행 금지. GitHub CI와 Owner 격리 실험은 병행 가능.
- 실제 제품과 무로봇/격리 DDS/오프라인 컴포넌트 측정은 scope 분리. Native RTF가 1로 제한된 fixture에서 RTF 차이가 작으면 ceiling effect로 판단하며 실제 제품 개선율 추정 금지.
- 실패/누락/비교 불가능한 결과는 RED/HOLD 및 원인 기록. 동일 실패 recipe 반복 금지. 성능 목표가 미달이어도 CI PASS를 취소하지 않는다.
- 각 단계의 실제 제품 A/B는 기존 Owner GUI/TTY와 직접 승인 및 T03 시작이 필요; SentinelX가 자동 승인하거나 motion/GUI action을 조작하지 않는다. 사용자 직접 수행한 원본 및 결과를 SentinelX로 회수/독립 분석. 이전 DDS-only 실패 RTF 31.06%는 matched native baseline이 아니다.

## 단계별
| Stage | 비교 | SentinelX | 완료 증거 |
|---|---|---|---|
| RTF04 | 동일 RTF04 제품 PIN legacy/native raw recorder, 나머지 flag 동일 | no-robot native RTF + archived DDS ABBA 우선, 실제 GUI OFF 쌍 | Native RTF 4 windows, CPU/row, raw parity, strict B |
| RTF05 | RTF05 PIN legacy/native recorder 동일, TF offline flag 0/1만 변경 | 동일 원본 safety rows Writer ABBA 및 실제 GUI OFF 쌍 | TF file hash, unchanged safety, native RTF delta |
| RTF06 | 이전 기능 고정, dedicated TF ingress OFF/ON | 실제 격리 DDS+동일 PC RTF, exact stamp and late arrival | native RTF delta, TF age/gap, stop/cancel |
| RTF07 | component A/B + matched full product | GPU/CPU/RTF and probe overhead | measured contribution, selected configuration |
| RTF08 | accepted baseline vs selected final | local GUI Owner approval and evidence collection | all 4 native RTF >=0.8, strict B and clean exit |

## 실행 상태 (등록 시)
RTF04 full CI 46783003988 PASS; RTF05 full CI 46786968314 all 4 jobs PASS, independent QA artifact 15560580912. Owner goal remains ACTIVE/HOLD. RTF04 no-robot concurrent archived DDS ABBA registered in analysis branch source 2aa72891a1105c5b78d576c6874ebb7680ccbc5b, SentinelX job_8cfde3157b61. This fixture uses existing original archive 1291dd7987d3d13c070c8f0865e7effd76803f4540b8a8234288776d44fc1f8b, full 51-subscription isolated contract, recorded TO_RETURN five-second workload, no motion. Its outcome is not a full-product RTF result. Actual full product matched trial still requires Owner consent. RTF06 actual product registration pending. 
SentinelX external completion does not by itself invoke an AI agent; remote execution and evidence retrieval via connected tool are available. Do not claim automatic GitHub→SentinelX callback until actual validation. 

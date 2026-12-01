# SmartDish E — 본래 제품 개발 복귀 및 지원 인프라 동결 (2026-12-01 KST)

## 결정
지원 인프라의 독립 개발을 동결한다. 배포된 Watchdog는 유지하되 신규 검수 및 기능 확장은 제품 목표 수행 과정에서 필요한 경우에 한한다. 제품 개발의 정확한 재개 지점은 PERF07_COMPACT. 제품 기능 변경, 신규 물리 미션 호출, 사용자 PC 설정 변경은 본 정리에서 수행하지 않는다. 기존 실패/성공 증거와 기능 PIN을 변경하지 않는다.

## 제품 개발 현황
| 범위 | 현재 판정 및 다음 행동 |
|---|---|
| A/B/C/D 및 E-PROD | 기존 개별·통합 CI 성과 계승. 실제 private 모델 품질 및 사용자 인수와 구분 |
| ARCH-G00/01 | 원 감사/설계와 한계 보존 |
| ARCH-G02 | 기존 guard 권한 유지, 관측/검증 경계 개선. 독립 live safety authority 미채택, 완전한 동등성 입증 아님 |
| ARCH-G03/04 | 최신 PERF06 동일 PIN actual OFF/synthetic ON + strict B PASS |
| ARCH-G05 | 이전 릴리스 후보 46532843109 PASS (Owner candidate only); PERF07 이후 최신 후보 영향 기반 재집계 필요 |
| PERF01 | 감사 범위 PASS |
| PERF02 | BASELINE_SCOPE_PASS_WITH_LIMITATIONS / CLOSED_FOR_DEVELOPMENT; 같은 Owner 실제 후보 비교 미완 |
| PERF03 | COMPONENT_PASS + NOMINAL_OFF_L2_INHERITED_PASS / CLOSED_FOR_DEVELOPMENT |
| PERF04 | nominal OFF scope PASS, 기존 안전 권한 불변 |
| PERF05 | profile L0, runtime manifest L0, archive I/O L1 PASS; 최신 paired CI runtime manifest 검수 계승 |
| PERF06 | native strict OFF/synthetic ON pair GOAL_PASS; performance/Owner 인수 별개. run 46608279326, functional PIN 813572337147a885886e8c3ed089b9da57d219dd, report head 3279b40f0d451ac5b6da6884297b9b84b25a82d4 |
| PERF07 | READY; 기존 compact 구현/wrapper 재사용, 원본 불변 및 정확 provenance/hash/CRC, negative cases, actual archive replay, one-shot GUI 기본 및 RQ04 연동 |
| PERF08 / ARCH-G06 | HOLD; 동일 후보 실제 Owner WSL2 OFF -> synthetic ON -> separate private admission + actual ON, strict B/raw/visual approval, matched performance. CI-only Scan/Pose admission을 Owner에 그대로 적용하지 말고 안전/설치/실행 영향 검수 |
| 최종 제품 배포 | HOLD; 최신 G05/R1~R10 증거 집계, 사용자 명시 승인 후 PR73→72→66→main 순차 통합, 관련 변경만 회귀, release manifest/report |

## 지원 인프라 동결
- Level4 실제 bounded development / goal loop PERF06 PASS (46609610574); 범용 자동 수정 아님. 새 PERF07 recipe 미등록이므로 제품 개발 진입 시 필요한 범위만 등록.
- Level5 watchdog actual isolated restart/dedup PASS (46613282245→46613344207→46613430683), PR75/76 main 배포 완료. Bot-dispatched fixture 46614724701 종료 이벤트 미관측, fallback dry-run 46615149595 PASS. 실제 scheduled recovery, live interrupted product controller, ambiguous claim/dispatch 미검수. 기존 예약 경로는 유지, 별도 자동화 완성 연구는 보류. 컨트롤러의 고정 fixture PIN ac1e20746cbb3942a762c86c6c16c4932fbef356 보존.
- RQ01 read-only readiness PASS; RQ02/03/04 제한된 dispatch/probe/retrieval 성과 보존. RQ04 full compact retrieval는 PERF07에 필요한 범위만.
- 무료 정책, exact SHA, fail-closed, safety threshold, no identical-source retries, private rights and GUI/TTY user approval 불변. 추가 cold/stress 연구 및 OS 안정화는 제품 범위 외. CI와 Owner 검수 구분.
- GitHub Artifact는 보존 기간이 있는 원본이므로 ID/digest/expiry를 원장에 기록한다. 영구 Git 기록이 원본 바이너리의 영구 보관을 보장하지는 않는다. 이후 필요한 원본을 만료 전 별도 보존 또는 검수에 활용한다.

## 실행 순서
1. PERF07 existing compact audit -> actual existing archives and negative tests -> wrapper + SHA/script hash + full original locally retained; compact never acceptance -> scoped CI.
2. G05 candidate refresh: R1–R10 impact and installed origin/config, unchanged native pair inherit, changed boundaries only reverify. Assess CI-only Scan/Pose candidate Owner applicability and existing runtime requirements; no automatic motion authorization.
3. PERF08: WSL2 GUI exact pin OFF first; only PASS then synthetic ON; then private model admission/actual approval ON. Separate functional/reliability/performance review and full strict original evidence. User visual confirmation and explicit release approval.
4. Product PR73 ->72 ->66 ->main after owner approval and changed-boundary merge checks. Existing PR74 draft not required; infrastructure PR75/76 merged separately.

Primary references: SMARTDISH_G06_PERF_DEVELOPMENT_SPEC_KO.md; SMARTDISH_ARCHITECTURE_DEVELOPMENT_SPEC_KO.md; 07_E_ACCEPTANCE_SCOPE_KO.md; PERF_AUTO_STATE.json. The current machine-readable PERF_AUTO_STATE.json remains unmodified (native goal PASS / next_task PERF07_COMPACT); this handoff is an additive checkpoint.

# G06-PERF 작업 및 검수 원장
기준: 2026-12-01 KST, 사용자 로드맵 승인. 계획 커밋 이후 구현 전 상태. seed e171058db9f754c659d026c075f29b93eb436b58, RED functional SHA 6841b481e7cbe2cc1afcc1cbada4e6d04c773c82. G06 Owner OFF FAIL; synthetic/private HOLD. 기존 G00~G05 판정은 변경하지 않는다.
| 단계 | 상태 | 산출물/다음 행동 |
|---|---|---|
| PERF-01 | READY | feature inventory 및 dependency matrix 읽기 전용 감사 |
| PERF-02 | NOT_RUN | 동일 조건 성능 baseline 및 budget |
| PERF-03 | NOT_RUN | 무손실 recorder 개선 및 replay/DDS |
| PERF-04 | NOT_RUN | TF/물리 최적화와 안전 동등성 |
| PERF-05 | NOT_RUN | profile contract 구현·negative |
| PERF-06 | NOT_RUN | L2 OFF/ON strict B 및 세 축 판정 |
| PERF-07 | NOT_RUN | compact wrapper 통합 및 CI |
| PERF-08 | HOLD | Owner OFF/synthetic/private 실제 인수 |

기존 compact 구현/로컬 검수 보고는 별도 보존, 원격 CI/runner 연결 미완료. [RED 분석](../E_G06_OWNER_OFF_RTF_REGRESSION_20261201_KO.md).
각 단계별 입력: requirement/predicate, baseline SHA/run/env/profile/artifact/hash, candidate functional SHA/report HEAD, transitive dependency diff, safety/evidence/functional/perf impact, hypothesis, minimum gate, actual CI/job/artifact results, metrics before/after, residual, owner, decision. 상태 READY/IN_PROGRESS/NOT_RUN/FAIL/HOLD/PASS/INHERITED_PASS를 정확 scope로 기록. CI 미종료/누락/UNKNOWN은 PASS 아님. 변경 없는 기존 검수 반복 금지. 다음 단계 전 현 단계 완료 판정과 교육용 보고서 커밋 필수. main 병합/권한 변경 별도 승인.

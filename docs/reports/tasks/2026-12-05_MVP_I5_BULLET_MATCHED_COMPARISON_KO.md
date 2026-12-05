# I5 — Bullet matched ODE actual 비교 검수

2026-12-05 Owner WSL2 GUI 동일 RELIABLE STOP Odom, LOCALHOST, MPPI1500, 1ms DART step, contact stride100. 세 독립 raw archive SHA256 및 원본 파일 해시 대조. 9개 normalized static fingerprints 동일 (run/source 경로 및 collision detector 제외). 모든 route match, STOP, DDS cross 9/9, 기존 every-step physical derivative 및 loaded contact support pass.

| Arm | Whole Native RTF | TO_TABLE | TO_RETURN | TO_HOME | Loaded Solver μs | Loaded Physics μs | exit |
|---|---:|---:|---:|---:|---:|---:|---:|
| ode 20261205T133630Z-424 | 47.54% | 62.44% | 34.93% | 61.46% | 1139.71 | 1914.30 | 0 |
| bullet 20261205T104208Z-422 | 53.82% | 61.51% | 44.85% | 61.04% | 532.39 | 1243.38 | 0 |
| bullet 20261205T105924Z-423 | 53.71% | 60.85% | 45.03% | 60.84% | 549.95 | 1250.41 | 1 |

전체 +6.226%p, 반복 차 0.112%p. 적재 Solver 평균 541.17 μs, Physics 평균 1246.89 μs. 진단용 한 ODE + 두 Bullet 비교, 정식 BAAB 아님. Bullet 2차 원본 종료 RED 보존. 실제 물리와 STOP은 범위 한정 검증; 제품 인수/정식 물리 HOLD.

P00: 추가 I5 서버 상세 interpose 계측은 제품 기능이 아니므로 제거한 별도 실행 프로파일에서 기존 Native RTF/STOP/ECM/Raw recorder/Contact/TF/센서/동적 식기와 RELIABLE STOP 계약 유지. Passive Pose complete-row writer 수정 후보를 별도 검수. 최종 RTF 목표 1ms sim step 당 1.25ms wall 이하; 현재 Bullet 적재 2.225ms native 평균, main CPU ~1.60ms. CPU와 scheduler/wall residual은 인과 합산 불가. 추가 성능 최적화는 실제 필요 기능과 QA 분리, Owner 런타임 및 서버 처리 비용에 집중.

Evidence: docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_matched_collision_review_20261205.json
SHA256: e379cc8cbcebe7d00b013df4cf83fc44a0e9fdaf234408ddea8770f7dabb5536

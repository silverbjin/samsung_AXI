# P3 관측 수정 코호트 — 신규 A1 전체 JOIN

- Runtime/reviewer 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6, run 20261203T070613Z-300007, claim P3_A1_7ad6a887_300007, job job_7e0e07b2e05e. 기존 CI47052586186 22/22 및 Local63/63 계승. 신규 cohort B1과 fingerprint 13/13 일치.
- Claim 생성 2026-12-03T07:06:13.586Z; 실제 Local 2026-12-03T07:06:39.239909+00:00~2026-12-03T07:13:25.654480+00:00, 406.41s exit1. 기존 Gazebo post-route RED, no residual. 전체 stdout offline reviewer 2026-12-03T08:18:38.385Z~2026-12-03T08:18:56.689Z exit0 13.6s. 신규 시뮬레이션 반복 없음. 직접 chat tool SentinelX, event-driven/AI repair 아님.
- Archive SHA256 fc02e733be4a27ce04a6fe7c18d02b3de13a6d98c23c80cd762f0e3a1820e0ca, 107123522 bytes, 132 internal files verified, 201831 complete ECM rows. 원본 Local 보존.
- 실제 EMPTY TO_RETURN loaded_ids=[] ACK, 9/9 identity ACK, first_fault null, TF/recorder exit0, no forced/early exit. 기존 관측 contract fault 재현 안 됨. STOP/physics/control safety PASS.
| Window | Native RTF | samples | native real/steady |
|---|---:|---:|---:|
| TO_TABLE | 49.509071% | 853 | 1.000004541091957 |
| TO_RETURN | 53.971644% | 1198 | 1.0000009644309753 |
| TO_HOME | 53.747327% | 1049 | 1.0000141221352947 |
| ALL_ACTIVE | 53.277477% | 3283 | 1.00000055704033 |
- TO_RETURN 6.965832260950627m, 101 points, physical steps 168152. B1 대비 TO_RETURN 단일 쌍 차이 23.165874pp; 네 Arm 실제 비교기 판정 전 인과관계 확정 금지. No product acceptance, RTF80 not met.
- Entire received stdout docs/reports/smartdish/e/performance/evidence/p3_a1_20261203T070613Z-300007/full_review.json SHA256 f37dcefb3038383935e0d9aaf022cfec2ac9e2ab8974bcbba3f60b2a5adfad05, capture manifest f907c013b0737dc51a21e3757b69ee2c233df78a064570744b3ae9b9a63e00a8, observed identity extract 57188e90c22aff8ca7abd60c72ec3fba3f4eb266acb6099ec1cfa6c71d8ffe39. SHA computed on exact received ASCII text, not claimed independent Local file digest. Original archive verified by actual reviewer intake. Claim CLOSED_FULL_RAW_JOIN, 2/4 cohort, next READY_P3_A2_EMPTY_ADMISSION. No PR95/main changes.

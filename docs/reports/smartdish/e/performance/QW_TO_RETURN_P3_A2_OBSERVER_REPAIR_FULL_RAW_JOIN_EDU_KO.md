# P3 관측 수정 코호트 — 신규 A2 전체 JOIN

- Runtime/reviewer 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6, run 20261203T081950Z-300008, claim P3_A2_7ad6a887_300008, job job_5738c2f0b0ab. 기존 CI47052586186 및 Local63/63 계승. B1/A1 fingerprint 13/13 일치.
- Claim 2026-12-03T08:19:50.551Z; Local 2026-12-03T08:20:17.993940+00:00~2026-12-03T08:26:56.833772+00:00, 398.84s exit1. 기존 Gazebo post-route RED, no residual. 실제 offline reviewer 2026-12-03T08:31:54.816Z~2026-12-03T08:32:13.180Z exit0 13.55s. 직접 chat tool SentinelX, event-driven/AI repair 아님.
- Archive SHA256 b7bd69d4466472ad4b1c7b77bed4d4018e259fb2a910e48e1ad4691e7de3e18f, 107210811 bytes, 132 internal files verified, 203263 complete ECM rows. Local 원본 보존. 9/9 identity ACK, EMPTY IDs [], TF/recorder exit0. STOP/physics/control safety PASS.
| Window | Native RTF | samples | native real/steady |
|---|---:|---:|---:|
| TO_TABLE | 53.302434% | 801 | 0.9999887181949741 |
| TO_RETURN | 55.082666% | 1220 | 1.0000011518205645 |
| TO_HOME | 55.540597% | 972 | 0.9999976787403153 |
| ALL_ACTIVE | 55.301115% | 3175 | 0.9999992770934979 |
- TO_RETURN 6.980956610201706m, 101 points, physical steps 168609. A1/A2 empty drift 1.111022pp; final BAAB 판정은 B2 이후 실제 comparator 사용. RTF80 미달.
- Entire received stdout docs/reports/smartdish/e/performance/evidence/p3_a2_20261203T081950Z-300008/full_review.json SHA256 0c9c72e67a1303fe5e89607d539b594acfc81b2e333afd42f685f222c8ebe986, manifest 907d19151f20b757a9e2cc79022ef89c40d0b60e5d9542b2d6eb84c879b51422, identity extract db651dd45e9021d379b3d5bba32975cd71918ca2229473c9813186dcddea1211. Exact received ASCII hash, not independent local receipt file hash. Original archive verified by reviewer intake. Claim CLOSED_FULL_RAW_JOIN, 3/4 cohort, next READY_P3_B2_LOADED_ADMISSION. PR95/main unchanged.

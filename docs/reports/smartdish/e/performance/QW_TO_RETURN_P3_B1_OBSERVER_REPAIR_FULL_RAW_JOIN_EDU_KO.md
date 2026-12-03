# P3 관측 수정 코호트 — 신규 B1 전체 JOIN

- Runtime/reviewer 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6, run 20261203T065106Z-300006, claim P3_B1_7ad6a887_300006, job job_fbc415d60f26. 기존 CI47052586186 22/22 및 Local63/63 계승. 기존 B1 역사 증거만 유지, 이번 cohort B1 신규 run.
- Claim 생성 2026-12-03T06:51:06.110Z; 실제 Local 2026-12-03T06:51:30.915138+00:00~2026-12-03T07:01:21.974750+00:00, 591.06s exit1. 기존 Gazebo post-route RED, no residual. 독립 reviewer exit0 19.46s; 전체 stdout 보존용 오프라인 replay 2026-12-03T07:04:57.588Z~2026-12-03T07:05:21.161Z exit0 18.96s. 두 결과 RTF/내부 파일/ECM 행 일치. 시뮬레이션 재실행 없음. 직접 chat tool SentinelX, event-driven/AI repair 아님.
- Archive SHA256 57d9fbf1e480e2d6dfa401c8e8d0f87935f477301c479ae174eda02eebdcb07e, 175507907 bytes, 140 internal files hash verified, 209131 complete ECM rows. 원본 Local 보존.
- 실제 Identity 9/9 ACK, first_fault null, TF/recorder exit0, no forced/early exit. LOADED [159,164,169], LOAD/UNLOAD verified, STOP/physics/control safety PASS. EMPTY 실제 실증은 다음 A1.
| Window | Native RTF | samples | native real/steady |
|---|---:|---:|---:|
| TO_TABLE | 52.016280% | 809 | 1.000001666771396 |
| TO_RETURN | 30.805770% | 2114 | 1.000000422214468 |
| TO_HOME | 44.312303% | 1214 | 0.9999998242981649 |
| ALL_ACTIVE | 39.451054% | 4550 | 1.0000004378018639 |
- TO_RETURN 6.98047862424415m, 101 points, 13 fingerprint, physical steps 165975, tray positive 66934, max center 2.926mm; control guard samples 267824. No product acceptance, RTF80 not met.
- Entire received stdout docs/reports/smartdish/e/performance/evidence/p3_b1_20261203T065106Z-300006/full_review.json SHA256 9d60c6452f139a2479ac29b6c25df8e4d29b949c2e1bb72cf936823ec481e148, capture manifest 71751ebf892adbe3a6ea9d564f03a79157149d21f23c1b4d3bc8cc31fb20bd81, observed identity extract 1aeeacb696f306505126c6306d0091d9c83ddd7860803e91966fbc7cf7717455. SHA computed on exact received ASCII text, not claimed independent Local file digest. Existing archive digest validated by actual reviewer intake. Claim CLOSED_FULL_RAW_JOIN, 1/4 new cohort, next READY_P3_A1_EMPTY_ADMISSION. No A2 until A1 full join. No PR95/main changes.

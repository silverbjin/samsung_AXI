# PERFORMANCE_BASELINE — Owner OFF RED / v0.1 partial
기준 원본: PIN 6841b481e7cbe2cc1afcc1cbada4e6d04c773c82, run 20261201T004411Z-4415, original ZIP SHA256 75f98a9f9846174711850a5dfec1f141e882aa0fbb0c5221032e4ce733ca39d2. [기계 판독 결과](PERFORMANCE_BASELINE.json) 및 [교육 보고서](G06_PERF_02_BASELINE_EDU_KO.md). 측정 범위 accepted→stop_verified; ALL은 전체 recorded /clock.
| phase | wall seconds | sim seconds | effective RTF |
|---|---:|---:|---:|
| PRE_FIRST_GOAL | 13.868 | 6.312 | .455149 |
| TO_TABLE | 123.442 | 43.860 | .355308 |
| interleg incl LOAD/wait | 25.326 | 10.286 | .406142 |
| TO_RETURN | 241.845 | 62.489 | .258384 |
| ALL | 405.183 | 123.163 | .303969 |
| UNLOAD/TO_HOME | NOT_RUN | NOT_RUN | UNKNOWN |
CPU recorder113.409%, TF113.097%, CPU PSI some avg10 median25.1%, IO PSI median0. Raw rows334206, local drop0, 121086 /clock, rewind0; per-CDR hash and logical hash verified. Local recorder completeness does not prove publisher/DDS completeness.
## Budget draft
Legacy 80–90% user observation; >=.80 aspirational only. Same Product baseline matched environment still HOLD. Compare native and effective separately by phase. Normal required local drop/overflow 0 (existing contract); existing control freshness/stop/strict B unchanged; no performance gate relaxation. Missing native/gpu/producer/thread/queue metrics marked UNKNOWN, not zero. CPU target is measured reduction in identical workload without loss; final tolerance to be set after matched baseline. Baseline status HOLD_UNMATCHED_BASELINE; no qualification.

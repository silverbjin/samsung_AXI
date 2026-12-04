# P3 BAAB — 목표 중심 최종 진단 및 정식 비교 HOLD 인계

## 판정
QW_P3_BAAB_BATCH_INCOMPLETE. 동일 runtime/reviewer 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6. 3/4 strict full JOIN, two B2 terminal failed attempts preserved, all claims closed. Formal compare() not executed because fourth strict receipt absent. No artificial pass. Scope-limited diagnosis completed. Product acceptance false, owner HOLD, Gazebo diagnostic RED preserved.

## 실측 결과
| Arm | Run | TO_RETURN Native RTF | samples | 상태 |
|---|---|---:|---:|---|
| B1_LOADED | 20261203T065106Z-300006 | 30.805770% | 2114 | full JOIN |
| A1_EMPTY | 20261203T070613Z-300007 | 53.971644% | 1198 | full JOIN |
| A2_EMPTY | 20261203T081950Z-300008 | 55.082666% | 1220 | full JOIN |
| B2 최초 | 20261203T083302Z-300009 | 28.882474% | 2220 | probe finalization RED; physical PASS |
| B2 제한 재검수 | 20261203T084840Z-300010 | 33.650917% | 1922 | probe exit0; physical support RED |

최초 B2는 실제 계측 JSON 완료 후 Python finalization SIGABRT. 기존 strict reviewer P3_QA_PROBE. 별도 원본 검수: 140 internal files, 222100 ECM rows, physical 177554 steps PASS, tray 65972/65972, no missing ground/tray, no unexpected contact; 101 point geometry and 13 fingerprint identical. 실제 pinned geometry_match() 6/6, max path 0.23098268826564655m. 동일 PIN의 세 JOIN arm 및 최초 B2만 활용한 참고 산술: loaded 29.844122%, empty 54.527155%, effect 24.683033pp, drift 1.923296pp. Not actual compare() verdict.

재검수 B2: 498.6s, probe exit0, all 9 identity ACK, TF/recorder exit0, actual strict P3_QA_PHYSICAL. 140 archive files verified, ECM217600 rows complete. TO_RETURN 66415 physical steps, positive tray66413; at 82.134 and 82.955 sim seconds, positive tray support unproven, each isolated 1 step; ground all present, no unexpected pair, max center 2.947mm, mast gap 10.035mm. Not proof of actual fall or collision, and not physical PASS. Sensitivity arithmetic replacing first B2: effect 22.298812pp, drift 2.845147pp. Retry geometry/fingerprint not independently completed. No cherry-picking or combined receipt. Original B2 and retry both retained.

## 경로 (최초 B2 참고군)
| Pair | start m | end m | max m | length relative % | geometry_match |
|---|---:|---:|---:|---:|---|
| B1_LOADED/A1_EMPTY | 0.003156 | 0.018526 | 0.071365 | 0.209819 | PASS |
| B1_LOADED/A2_EMPTY | 0.006197 | 0.017132 | 0.167133 | 0.006847 | PASS |
| B1_LOADED/B2_INITIAL_NONJOIN | 0.011430 | 0.017758 | 0.021842 | 0.228073 | PASS |
| A1_EMPTY/A2_EMPTY | 0.009219 | 0.007674 | 0.230983 | 0.216652 | PASS |
| A1_EMPTY/B2_INITIAL_NONJOIN | 0.008432 | 0.005469 | 0.065421 | 0.018292 | PASS |
| A2_EMPTY/B2_INITIAL_NONJOIN | 0.017612 | 0.002303 | 0.171069 | 0.234904 | PASS |

## 목표 중심 결론
Both B2 measurements lower than EMPTY repeats by >20pp. Actual matching first cohort provides strong diagnostic evidence that payload condition is associated with TO_RETURN cost, not isolated proof of physics solver component. P4 optimization direction: single factor payload-associated physics/contact or observer cost, retain actual support/geometry/safety. Empty baseline below 80, independent bottlenecks remain. Do not expand probe finalization or support observer infrastructure unless needed for a formal decision. User-approved goal-first policy used: one bounded B2 retry, then offline evidence rather than infinite retry. Do not relax physical acceptance. Formal result requires explicit narrow diagnostic-only policy review of first B2 post-output probe failure or separately justified new B2 run; no more automatic retry. P4 not implemented. No new CI/AI paid calls, no PR95/main changes.

## 증거 및 자동화
docs/reports/smartdish/e/performance/evidence/p3_baab_observer_repair_7ad6a887/scope_limited_comparison.json, docs/reports/smartdish/e/performance/evidence/p3_baab_observer_repair_7ad6a887/arm_evidence_manifest.json, docs/reports/smartdish/e/performance/evidence/p3_baab_observer_repair_7ad6a887/timing_evidence.json. Stored selected actual stdout values, not byte-exact full output. Geometry/fingerprint script first PowerShell quoting failed then corrected read-only invocation exit0 4.56s. Original tar local. Direct chat tool dispatches, not autonomous events; missing exact QA/terminal/ACK timings marked unavailable. PR95 U04–U09 may use actual operational transitions and failures, not count as AI repair or event-driven success. Current claims closed, no active job. Final scope-limited handoff only.

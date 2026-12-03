# P3 B2 — 계측 종료 RED 및 동일 PIN 제한 재검수

- Runtime/reviewer 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6, B2 run 20261203T083302Z-300009, claim P3_B2_7ad6a887_300009, job job_c7cfd4507c21; Local 2026-12-03T08:33:28.909118+00:00~2026-12-03T08:43:10.516555+00:00, 581.61s exit1. Archive 4295b31a51421127ccf529002be3eeb3e61da1591d9b9d23b29e2e6d7b50a098, 174289391 bytes, local preserved. Existing raw reviewer intake verified archive and passed terminal, STOP, control safety, transfer, observer close before P3_QA_PROBE. Physical full QA after this gate not executed; no full JOIN.
- Actual 9/9 Identity ACK, TF/recorder exit0, no residual. Probe parent receipt child_exit=-6 forced=false error=null status=PERF_DIAGNOSTIC_HOLD. Exact log: PERF_PROBE_RESULT=MEASURED_REVIEW_REQUIRED then Fatal Python error: init_threadstate: thread state already initialized; Python runtime state: finalizing. Source main() writes and closes JSON then prints measurement; actual fatal occurs after output. No proven exact thread teardown root cause beyond log. Independent read-only measure() exit0 1.03s, receipt/measurement SHA match, 4933 samples, callback errors0, no truncation, stop_requested=true, last sample after last STOP by 233130558ns. All four window coverage and time gates PASS. No product acceptance.
| Window | Native RTF (metric only) | samples |
|---|---:|---:|
| TO_TABLE | 48.013278% | 895 |
| TO_RETURN | 28.882474% | 2220 |
| TO_HOME | 49.088747% | 1336 |
| ALL_ACTIVE | 39.068659% | 4871 |
- Exploratory arithmetic only: loaded mean 29.844122%, empty mean 54.527155%, effect 24.683033pp, drift 1.923296pp. No actual BAAB comparator or full B2 receipt; 6 route pair outcomes unknown. Do not promote. Prior allowed shutdown exception only Gazebo; no new exception without explicit approval. Current product acceptance false, owner HOLD.
- Failure evidence docs/reports/smartdish/e/performance/evidence/p3_b2_20261203T083302Z-300009/probe_terminal_failure.json; original B2 logical claim CLOSED_TERMINAL_FAILURE_PRESERVED_NOT_JOINED after actual job terminal and cleanup. Three passed arms unchanged. Bounded one same-pin retry, new run/UUID/claim, prior failed run retained, no favourable outcome selection or gate relaxation. If recurs, HOLD for scoped diagnosis. PR95/main untouched; actual AI repair0, direct chat tool execution. No P4/P5.

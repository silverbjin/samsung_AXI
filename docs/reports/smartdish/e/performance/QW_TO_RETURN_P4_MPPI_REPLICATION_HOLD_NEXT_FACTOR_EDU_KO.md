# P4-02 MPPI 반복 검수 종료 및 후속 후보 결정

- PIN 23569ed12ce01dd37564d8d4ac92b375fa5db793, run 20261203T135024Z-300013, job job_a00664326280, exit1, 478.6s, archive 5e3e934474a64cbccf1c04ecdb5b25e78e04951bc245ffd7d1539552d15b46de; 140 internal files, 914733653 expanded bytes. Strict pinned reviewer reached P3_QA_PHYSICAL after STOP, safety, transfer, observer and probe checks. Separate read-only raw replay produced detailed failure receipt. No PASS promotion.
- TO_RETURN tray support 66061/66063, unproven at 108.843s and 109.216s sim, isolated steps; ground complete, unexpected pairs zero. This is missing positive evidence, not proof of dish fall. Similar B2 prior failure under batch 2000 means causal attribution to batch1500 unsupported. ECM raw retained; one partial post-route tail isolated in derivative only. Shutdown RED unchanged.
- RTF values are UNQUALIFIED diagnostics only; route and full fingerprint comparisons not reached in strict reviewer. No combining partial receipts.

| Window | First qualified candidate % | Repeat unqualified % | Drift pp |
|---|---:|---:|---:|
| ALL_ACTIVE | 47.2141 | 48.0716 | 0.8575 |
| TO_HOME | 59.8691 | 60.9409 | 1.0718 |
| TO_RETURN | 34.1988 | 34.7602 | 0.5614 |
| TO_TABLE | 62.1883 | 62.1413 | -0.0470 |

Decision: MPPI 1500 PARK; positive effect trend retained, formal replication HOLD. No additional automatic retry, first valid 300012 and both failures preserved. P3 frozen, P4-01 parked. No product promotion.

## Next P4-03
Read-only ECM tick TSV serialization cost screen. Actual Observer.cc PostUpdate synchronously writes 38 fields and flushes every 100 rows, distinct from already implemented QW05 contact pair storage. Existing P3 resource aggregates (B1 29.4335 CPU-s/sim-s vs empty 18.02–18.42) are not function-level causal proof. At B1 TO_RETURN 66.236 sim seconds /215.012 wall seconds, +3pp RTF requires approx 19.08 wall seconds saved (not equivalent to aggregate CPU seconds). Screen absolute cost on existing raw input, byte exact parity, 38 fields, ordering, timestamps, identity, flush cadence, error behavior and every-step evidence preserved. If no credible >=3pp critical-path potential, park without runtime dispatch. Restore batch2000 for independent factor evaluation, no mixed candidate. No new motion, source change, paid API, or PR merge in this decision. No new product shutdown exception. Full native archives remain on Owner machine; failure JSON and decision committed.

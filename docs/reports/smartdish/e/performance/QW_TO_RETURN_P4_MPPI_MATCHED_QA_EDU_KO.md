# P4-02 MPPI 1500 제한 재검수 독립 QA 및 matched comparison

- Source/reviewer 23569ed12ce01dd37564d8d4ac92b375fa5db793, run 20261203T133800Z-300012, SentinelX job job_db1d16176dd8, terminal exit1 / 484.18s, P3_SHUTDOWN_RED. 기존 no-goal NAV_NOT_READY 재발 없이 3구간 및 LOAD/UNLOAD 완료. Scope-limited independent diagnostic only, no product/Owner acceptance.
- 원본 archive SHA256 b9d997733376e6a8e7ca682fdd27d0c6fffa3793e1361eaff82dbeacff56dbae; 140 internal files, expanded 902227902 bytes, raw spool 541188392 bytes. 실제 원본 intake 및 raw replay, archive before/after SHA256 PASS. Complete ECM rows 221363; post-route partial tail 1 row independently classified and excluded only after complete route; raw original unmodified. Baseline receipt exact SHA256 verified. Full review and comparison JSON captured on Owner host.
- STOP replay PASS, physical PASS three legs, safety PASS, loaded IDs 159, 164, 169, TO_RETURN positive tray/ground 67061/67061, unexpected pairs zero, direct velocity commands zero. 12/13 fingerprint identical except authorized normalized params. Route length 6.976817m vs B1 6.9804786m, max resampled difference 28.14mm; relative length difference 0.0525%, matched true.

| Window | Baseline RTF % | Candidate RTF % | Delta pp |
|---|---:|---:|---:|
| ALL_ACTIVE | 39.4511 | 47.2141 | 7.7631 |
| TO_HOME | 44.3123 | 59.8691 | 15.5568 |
| TO_RETURN | 30.8058 | 34.1988 | 3.3930 |
| TO_TABLE | 52.0163 | 62.1883 | 10.1720 |

Decision: CANDIDATE_EFFECT_REQUIRES_REPEAT. All windows improved, TO_RETURN +3.39298pp >=3pp, no other window regression. RTF80 false. Repeat only the successful single-factor candidate for effect replication; not another error retry. Do not rerun baseline/P3. Existing product shutdown RED remains a release blocker; no gate changed. First failed 300011 retained. No paid API or product source change. This report stores receipt JSON, not a separate remote copy of the full native archive.

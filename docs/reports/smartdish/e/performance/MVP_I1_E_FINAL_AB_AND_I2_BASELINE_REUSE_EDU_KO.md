# I1-E WSL2 ECM 비교 종료 및 I2 기존 원본 재사용

동일 PIN A/B, 13/13 normalized fingerprint, 151/151 및 148/148 archive SHA. CI 47285749198 reviewer 6 tests + artifact CRC/SHA verified, 109 existing tests reused. Both routes 3/3 and independent raw STOP PASS, same load/unload IDs. Shutdown RED preserved.

| leg | ON | OFF | effect pp | validity |
|---|---:|---:|---:|---|
| TO_TABLE | 50.55 | 47.52 | -3.03 | matched |
| TO_RETURN | 30.71 | 28.01 | -2.69 | matched |
| TO_HOME | 54.80 | 45.96 | n/a | endpoint .1203m, length 7.52% HOLD |
| ALL_ACTIVE | 41.69 | 37.20 | n/a | HOLD |

CPU-s/sim-s 19.46→20.15,29.76→32.61,17.92→21.27; observed archive bytes 157810778→135402435 (-14.2%). Not same elapsed sim time; do not attribute entire byte delta solely to ECM. CI gain not reproduced on this single WSL2 pair; no causal reverse claim, no BAAB restart. Keep detail OFF as lightweight candidate, not proven local acceleration; preserve full QA ON. DDS clock and GPU/Disk decomposition not measured.

I2 baseline A_ON physical reuse: strict every-step A replay + independent B physical replay PASS, 178331 steps, 68125/68125 loaded tray positive support. One malformed final row 219.632s after last leg214.528s removed in derivative only under verified post-mission shutdown RED; raw SHA preserved. First B attempt missing contacts extraction, corrected only extraction and reran independent B, no simulation repeat. Full product QA not run. Reuse baseline only when exact normalized runtime/config except MPPI change verified; candidate 1500 needs actual live parameter, route, raw STOP, physical QA. No new baseline run by default. Next candidate admission implementation.

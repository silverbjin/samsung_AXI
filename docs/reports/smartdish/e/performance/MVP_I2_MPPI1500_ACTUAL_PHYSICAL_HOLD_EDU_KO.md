# I2 MPPI1500 actual matched diagnostic — physical HOLD

- Source 34a27362e104d8c4b358b11e023f23012c19010d, run 20261204T100315Z-306023, job job_2cee08df01cf, exit 1, 513.55s. Archive 151/151 verified, SHA c2918715b0baf5c2bcb8010353a6c0f5de369c355f8c3d7fd35cdce8891c7b11. Independent raw reviewer cc71e58dde967aff2880fd6c1fad297576d6c33666576ce4e974b70ed007b235. Actual live batch 1500, all three goals and raw STOP replay pass, same 3 dishes, zero capture/AI/direct commands, lifecycle ACK3, residual0. Existing Gazebo shutdown RED unchanged.
- Same Observer binary SHA, exact normalized world after removing ONLY validated source/run-specific observer output and binary path, all other fingerprint fields equal except raw/normalized params representation; normalized YAML differs only batch2000→1500. All 3 routes pass original geometry limits.

| Window | MPPI2000 | MPPI1500 | delta pp |
|---|---:|---:|---:|
| TO_TABLE | 50.5462 | 60.4284 | 9.8822 |
| TO_RETURN | 30.7054 | 35.0509 | 4.3454 |
| TO_HOME | 54.8005 | 61.2990 | 6.4985 |
| ALL_ACTIVE | 41.6902 | 47.4545 | 5.7644 |

- Strict ECM replay actual 44726/68405/60610 ticks; ground complete, loaded tray 68403/68405, isolated missing positive support at 79.407 and 79.820 sim seconds. Center max 2.933mm, min clearance 409.697mm, mast min 10.035mm, no unexpected pair. One partial row after all route windows excluded in temporary derivative only; original unchanged. Strict physical FAIL, independent B NOT_RUN. Missing positive contact proof is not proof of physical dish fall. No threshold changes.
- HISTORY_FIRST: DBG43 4a32ac0 fixed A evidence verdict, old P4 repeat 23569ed had same two isolated missing steps; both ancestors, current strict verifier blob identical to these and E/QW heads. main ECM file lookup 404. Classification known evidence boundary, not missing fix; no causal attribution to MPPI1500 alone. Prior P4 batch2000 failure also documented. No repeated experiment solely to obtain green.
- I2 holds promotion, preserve measured candidate; I3 independent qualification preparation proceeds using approved existing C++ ingress, Reader/SocketPump and exact MVP admission rather than P3 authority. Existing default batch2000 for isolated motion qualification until I2 promotion; no dispatch here. Preserve zero-loss gate, exact original mixed data, fail closed, no safety replacement before qualification. Existing old 103 record investigation not repeated. Product acceptance HOLD; no automation feature work.

# G06-PERF-01 — Dependency Matrix and Impact Cards
PIN 6841b481e7cbe2cc1afcc1cbada4e6d04c773c82; see FEATURE_INVENTORY_KO.md. Owner nominal shadow and CI additive safety path are NOT interchangeable.

| Boundary / ID | dependency | current decision | proposed change & gate |
|---|---|---|---|
| D→A→Nav2→CM→Gazebo F01 | old guard, exact action and odom dwell | preserve authority | none; any change targeted actual safety L2/L3 |
| Witness F02/F03 | raw pose, historical join, contacts, exact TF; runtime calls sample and exceptions affect fail closed | mixed, no disabling or offline relocation without proof | measure contact parsing and file I/O separately; safety decisions/first fault unchanged; replay + DDS + actual affected stop/physical |
| Gazebo PostUpdate F04 | strict B physical raw tick/identity support | mandatory ACCEPT capture | profile formatting/iteration, possible exact binary spool only after B equivalence, every-step continuity |
| SessionShadow→RawRecorder F05 | Owner runner sets four ARCH flags, starts child; independent raw QA | no authority but required evidence | first PERF-03 benchmark existing bytes with gzip vs uncompressed/binary; exact CDR/stamp/seq/hash & B verdict, bounded queue/error negatives; no runtime removal |
| SessionShadow→SafetyProcess F06/F07 | pose+TF+contact+CM graph independent subscriptions; snapshot→writer + heartbeat; owner review requires raw and safety review | no command authority in Owner nominal; still required ACCEPT | profile per callback/TF lookup/serialization/gzip/atomic writes; cache pure computations, no changed predicates/heartbeat timing |
| Shadow identity F08 | nav_event sent to child; heartbeat receiver; nominal accepted/stop transitions | required causal proof | exact UUID/event/order/age/latched faults retained; actual IPC negative |
| CI additive health/preaccept F09 | online only negative_case child_loss or preaccept, actual before_send/abort links | CI-specific authority; existing Owner admission prohibits preaccept | preserve separate negative contracts and tests, no global flag disable or authority promotion |
| Resource F10 | read-only thread every1s | required diagnostic compare | measure overhead, retain receipt and source/time |
| Owner review F12 | INTAKE→MANIFEST→B→RAW→SHADOW; all required | offline already, no live overhead assumption | format adapter replay + strict reject; no waiver |
| Provenance F13 | installed origin/config hashes/cleanup | preserve | compare actual resolved config, not just Git tree |
| Compact F14 | postmission full seal then optional derived upload | no live RTF effect | PERF-07 only |

## Initial performance impact cards (v3)
All cards candidate functional SHA unchanged; report HEAD separate; phase Owner OFF/loaded and blank tray. Baseline environment comparison not fully established, no performance PASS.
| Card | Evidence / hypothesis | Gate and disposition |
|---|---|---|
| P01 F05 | 113.4% process CPU; 523949572 logical bytes; gzip+Base64+SHA+JSON in live writer | CHANGED_RUNTIME if modified; REPLAY/L0/L1 DDS/IPC/targeted L2. PERF-03 priority |
| P02 F06/F07 | 113.1% combined process, 7939 snapshots/3584 beats; graph, exact TF lookups, contact per-hit, gzip, snapshot replace | mixed cost not isolated; PERF-04 profile before optimizing; preserve safety/QA |
| P03 F03/F04 | 28 sources, SDF update_rate 50, c000/c025 high volume, ECM 140400 ticks | source rate vs received & sim/wall denominator UNKNOWN; PERF-02 measure, no decimation |
| P04 F10 | 341 resource samples; CPU PSI25.1%; IO PSI0 | diagnostic only; overhead/thread attribution unknown; PERF-02 |
| P05 F12/F14 | full QA only after run success; compact is postprocess | DOC/LOCAL change separate; PERF-07 replay/negative, no RTF claim |
| P06 F01/F02 | TO_TABLE .356, TO_RETURN .258, NAV_TIMEOUT | existing safety/functional FAIL; native stats and comparable baseline absent; PERF-02; no timeout change |

## Safe profile classification
All four profiles retain old guard, live witness and required current inputs. Owner ACCEPT retains all raw/derived/physical inputs and independent strict review. Future DEV/PRODUCT reductions restricted to verified nonrequired diagnostic work, not automatic. FORENSIC explicit diagnostic scope; no product acceptance via reduced observation. Unknown dependencies remain retained. Off/On share same core; no branch rollback.
## Remaining uncertainty
Full transitive runtime call graph and environment-dependent middleware/installed external package equivalence not exhaustive; source-level primary boundaries established. Need per-thread/procedure CPU, native world stats, actual GPU load, producer-side contact rates, queue high-water and actual no-motion/loaded comparable baseline in PERF-02. Legacy archived generated runtime config unavailable in current evidence. No function removal/authority change permitted on these unknowns.

# E-PROD-DBG-16 — pose gap recovery gate ledger
## Audit checkpoint (2026-11-29 UTC)
No user rerun, no released PIN, no main merge. Historical accepted private owner PIN remains 103d13be6edd99e6367eec382adc93d95a9b1a39. Current source under review 4013146c1ed7bff8e9552df8b137a3611c2d3148.
| Gate | Evidence | State |
|---|---|---|
| G00 | Actual user run 20261129T015631Z-1459 archive 84/84 internal digests; CI 46210378475 verified | audit complete |
| G01 | 056f2a6 + adbc91f; CI 46215195541 first-fault actual and independent raw evidence | first-fault/callback implementation tested; source/bridge/full resource observability not fully closed |
| G02 | 34ab609 passive Gazebo transport tap and exact-header DDS/TF decisions, no safety relaxation | build success; actual run 46215932159 executing; WSL2 pose gap root not yet proved |
| G03 | Actual CI 46215195541 D CANCELING→ABORTED, UUID cancel ACK, zero dwell 1.302795812 s; synthetic UI/D threshold snapshot guard | actual cancellation validated; actual full UI/C lock transaction remains unverified |
| G04 | 34ab609 AMCL-only boundary candidate, filled map retained, occupied interiors UNKNOWN, free unchanged; same safety map; RED heavy replay deferred | offline hypothesis, actual physical and independent QA pending |
| G05 | 4bded97 + 4013146 unified run ID, host/PIN/mode verification, early fallback, no success without QA | latest L0 61/61, terminal-signal end-to-end and owner archive still open |
| G06 | 46214970411 RED build regression; 46215195541 RED physical registration; 46215932159 actual executing | no 3-cold-run acceptance |
| G07 | no new owner bootstrap/release | HOLD |
| G08 | reports DBG11–16, Draft PR 66 | ongoing |
## Latest actual CI receipts
- 46216130083 / job 141200555189: completed success, 61 passed, 4 Pillow warnings. Artifact 15291892292, reported ZIP SHA256 61023defb41849a531722d080f4bb5e00ad655cf8e072cf3798c3334b56ab804.
- PR run 46216134942 / job 141200569516: completed success.
- 46215932159 / job 141199946419: official stack build completed success, actual single-world mission in progress at checkpoint. No mission or QA PASS inferred.
## Next gate
Review exact final archive and first-fault if RED; match transport receive vs DDS callbacks vs TF adoption, distinguish CI registration from WSL2 gap, keep 250 ms / 0.10 m / 0.5 s and physical safety criteria unchanged. Complete same-PIN independent physical cold runs and fault injection before offering WSL2 rerun. No unsupported claims of automatic recovery.

# ARCH-G02-05 — Safety evidence scope re-audit during fixed nominal CI
## WHAT / WHY
Read-only evidence review while Run46411760481 on 6414ba1d11b0cd1689b0fe44da1cab7216f9aeac executes. No new product code, no duplicate actual mission, no relaxed safety requirement. Distinguish input detection, action transport, actual nominal comparison and actual negative physical response.
## EVIDENCE
- Real Jazzy input fixture Run46373305201 source a7d7339cd47b39cef16086ee3985de860fe47670 ZIP15354963912 SHA256 ee64a956a5ca3a76639880d4ae3121b923e1b2c0ff07e00a05c78785ff7309eb, 50 internal hashes verified again. 15 cases, all PASS, no velocity publication.
- Real Action fixture Run46381304853 ZIP15358029319 SHA256 c1b3866a1baff877b0e8d7c54e885a03975b9199dc2c51f7408945f8e89daba5, 21 internal hashes verified. Normal SUCCEEDED; candidate fault, expired heartbeat, wrong UUID CANCELED. Not Gazebo.
- Actual nominal accepted-bound comparison Run46380538535 source 66ef7a8ac476c2e5edad86d7403ec99f7432b95d ZIP15359310763 SHA256 738f4ed69a176a8830aa56bf847b8500cac6d1f972840d2020c59d7a45f9c6e4 TAR00e3f67dad223acde1a12dc309950224b8a8ac4bb73d5c5ba8540b02e6f9cd27, 140 internal SHA verified. QA ZIP15359001857 SHA256 50ca92fa2cc81a780ba5f699f0609b8e91a6a3871b6522986a3e9c4f0cc6b738. B PASS, raw observation integrity PASS, nominal safety comparison PASS. 7401 accepted-bound snapshots, 3701 heartbeats; no faults, 6744 exact current and 657 bounded original pairs (actual per-leg counts 1608/152,3161/333,1975/172).
- Actual observer loss Run46385551217 ZIP15360946556 SHA256 4a7787bb33aa2394fc03c3d2a07e365f55f2fc72e5d4c27a238c44b0c0ec7d10 TAR9c8860c9ae966f8cc93584738f0d64c6535422d85484685620bf1d0170e58b41, 126 internal files checked; QA ZIP15361251030 SHA256 f736be19f4cd54cbffb2fddfa524820e055ef673aad213e38b8309e3dae49c5b. First additive observer failure, exact UUID canceled, raw stop 1.454490642s/31 samples. Existing old guard healthy at fault. Nominal mission FAIL_EXPECTED, not product nominal PASS.
- Latest request-bound child fixture Run46411442572 ZIP15375385511 SHA256 2bd5d6ee6995d1a3a8c803b5243d7b9e6608128d4006296455696427ce886cf1, 54 hashes checked. 3/3, including initial TF pending3 receipts then exact ready, and sticky contact fault across acceptance.
## Actual remaining physical hazard traceability
| Requirement | Actual DDS input predicate evidence | Actual physical negative coverage |
|---|---|---|
| CM inactive | E_MOVING_SENSOR_OR_GRAPH | Not proven by CM injection |
| Scan stale | SCAN_FRESHNESS | Not proven |
| Odom stale | ODOM_FRESHNESS / ACTUAL_VELOCITY_LIMIT | Prior natural common fault, old guard first; not isolated additive proof |
| Clock reverse | CLOCK_EPOCH / ARCH_REQUIRED_SENSOR_INPUT_HEALTH | Not proven |
| Unexpected / unidentified contact | CONTACT_OBSERVATION | Not proven for actual physical hazard |
| Clearance | ACTUAL_MOVING_CLEARANCE | Not proven |
| Robot tilt | ACTUAL_ROBOT_TILT | Not proven |
| Loaded dish displacement | DISH_RELATIVE_POSE_smartdish_product_dish_00 | Not proven |
| Velocity | ACTUAL_VELOCITY_LIMIT | Not proven |
| TF loss / registration violation | ACTUAL_MOVING_REGISTRATION | Prior real TF-missing safe cancellation, not measured out-of-bounds registration |
| Invalid Odom / pose | ARCH_REQUIRED_SENSOR_INPUT_HEALTH | Not proven |
| Required observer loss | Separate actual child/IPC and Action fixture | Actual isolated Gazebo cancellation PASS |
## DESIGN BOUNDARY / NEXT
Old Witness.sample/_sample/end couples historical pose/TF evidence to clearance, registration, tilt, velocity and loaded dish checks. Do not suppress its exceptions or remove old guards yet. Current narrow initial request TF WAIT is not safety authorization. Run46411760481 must complete before advancing. For remaining actual negative verification reuse existing Product Session, actual Nav2 handle and raw-stop reviewer; keep CI-only explicit isolation, independent original evidence, first-fault classification and no nominal waiver. Physical risk tests require actual geometry/contact/pose effects, not substituted fixture messages reported as physical. Distinguish representative product failures from out-of-scope timing research. Failure closure for undispatched request remains open. No new threshold, timeout, Owner run, or main merge.

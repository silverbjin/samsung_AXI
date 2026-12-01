# ARCH-G02-05-02 — 독립 실제 DDS 안전 입력 구현 (실행 전)
## WHAT / WHY / AS-IS
Registration shadow actual archive GREEN. New safety candidate still lacked independent sensor freshness, clock epoch, contact, CM lease and actual DDS negative input. Existing live guard not changed.
## PROBLEM / EVIDENCE / ROOT CAUSE
Prior actual L2 observed 128 pending current TF samples but recent original pair within limits. Actual G02-05-01 did not invent missing graph/sensor inputs. Need separate DDS owning executor with real read-only service acquisition.
## TO-BE / HOW
LiveSafetyInputs attaches Scan/Odom/Clock/Contacts plus existing LatestPoseTf, uses existing CmLease and .4s poll, graph actual endpoints, no direct control publishers. Original headers, monotonic callback receive, no duplicate age refresh. Sticky raw input and identity faults, explicit accepted goal binding (fixture only until actual A hook connection). Contact publisher graph and event observations, silence not negative collision proof. Existing pure geometry evaluator and separate registration candidate; no recent pair used to turn current exact missing into PASS. Extra validation is shadow-only, not a contract change.
## TEST / RESULT
Actual Jazzy DDS/service isolated fixture: 15 cases normal and 14 negative (CM inactive, stale Scan/Odom, clock reverse, contact unexpected/unidentified, tilt, clearance, speed, dish offset, latest TF loss, registration, invalid Odom/Pose). Fixture endpoints publish zero velocity commands and no Nav2 action. Result pending CI.
## LIMITATION / LESSON
Real DDS fixture is not physical Gazebo fault injection or live safety authority. No process integration, real accepted UUID binding, heartbeat expiry or exact cancel/terminal proof yet. G02-05 not complete. Next review actual CI, then original archive raw sensor replay and live shadow connection with explicit process health, then actual fault-equivalence proof.

# ARCH-G02-05-01 — 실제 원본 재검수 GREEN
## WHAT / WHY / AS-IS
현재 원본 물리 pose와 최근 원본 TF 정합 쌍을 분리한 후보 안전 검수. 기존 G02-04 actual run 46369996646, B independent QA PASS. 기존 가드 변경 없음.
## PROBLEM / EVIDENCE / ROOT CAUSE
Current exact TF temporarily pending in successful real mission; original raw timestamp provenance remains. New replay uses exact real accepted, terminal and stop_verified events from raw_stop/nav_events.jsonl, not terminal+dwell approximation.
## TO-BE / HOW
Goal-bound RegistrationWindow. Same original stamp never restamped. Old pair expired at .5s or 250ms -> MISSING; malformed or bad registration -> sticky FAIL. Exact-current and recent-original-pending not merged as same state.
## TEST / RESULT
Run 46372689100 job 141692969028 completed success, source 0e09569effa55ec4181f5861ac98d87cdb4b4b20. Artifact 15354888038 ZIP SHA a48242ae928ded5de11e75ca09d4bd7d8887566bbedc535cb328ec67d2d5c2b2 verified downloaded. L0 8/8 and existing safety L0 8/8. Actual TAR SHA 221300c943274c95a549a3809615ee5eee5955322591576c86e627811bc693b8 129 files, prior B receipt source joined.
|leg|samples|exact current|recent original pending|max original age s|max lag ms|geometry faults|
|---|---:|---:|---:|---:|---:|---:|
|TO_TABLE|713|693|20|.229027|100|0|
|TO_RETURN|1340|1280|60|.382222|150|0|
|TO_HOME|1002|954|48|.334395|150|0|
All current raw robot geometry, loaded dish relative/skew/age/gap predicates passed in sampled actual replay. No missing/FAIL registration within these sampled accepted-to-stop windows.
## LIMITATION / LESSON
Not evaluated: actual independent graph and CM lease, Scan/Odom/Clock/Contact, live observer health, negative physics. Not live motion qualification; current TF pending is not current exact PASS. No safety equivalence or authority switch. Next actual independent DDS input fixtures and shadow connection.

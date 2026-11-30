# ARCH-G02 DBG01 — L1 Git ownership RED
WHAT/WHY: 첫 신규 CI 실제 종료 확인. Source e96e2fe2b108647cb0ee5487fa244fc9ef703e08, Run 46362872331, L0 job 141661774149 actual 5/5 OK (기존 PoseWindow RED 재현 포함), L1 job 141661773810 exit128 before DDS.
EVIDENCE: actual log "fatal: detected dubious ownership in repository at '/__w/samsung_AXI/samsung_AXI'". L0 artifact 15351381659 GitHub ZIP digest 3bd9726ff70048a7823c20e6dd19a4d09dec6b6dd19902364391863b1fbab497; L1 15350264069 digest fcf8d9386456d416aced2281f0b3a0ba98f885d412c649cece55ce9f889a8fae. Metadata only, raw ZIP not recomputed. L1 no ROS evidence; preserve RED.
ROOT CAUSE: container checkout ownership trust at git rev-parse; same known failure type in prior E original ledger. Not TF/ROS failure.
HOW: exact GITHUB_WORKSPACE safe.directory in ephemeral CI container, no wildcard, verify actual SHA vs GITHUB_SHA; no ROS runtime or safety change.
TEST: new branch push focused L0/L1; GREEN pending actual run. LIMITATION: no Gazebo, safety equivalence or product acceptance. LESSON: environment bootstrap RED before any DDS must not be classified as control failure. No arbitrary retry or timeouts changed.

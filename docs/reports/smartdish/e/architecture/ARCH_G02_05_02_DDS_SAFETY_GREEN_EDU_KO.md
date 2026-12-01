# ARCH-G02-05-02 — 독립 안전 DDS 입력 GREEN
## WHAT / WHY / AS-IS
Actual DDS safety input observer with existing CM lifecycle lease, raw Scan/Odom/Clock/Contacts and latest original Pose/TF. No control outputs. Prior G02-05-01 registration replay only verified geometry.
## PROBLEM / EVIDENCE / ROOT CAUSE
Current sensor validity, latest TF loss and graph conditions need independent evidence instead of trusting previous historical joins.
## TO-BE / HOW
One owning executor, explicit goal identity, existing .4s read-only CM poll and lease bounds, original header/no duplicate renewal, sticky input faults. Fixture only; no live actual A binding yet.
## TEST / RESULT
Source a7d7339cd47b39cef16086ee3985de860fe47670; Run 46373305201 / Job 141694922626 success. Artifact 15354963912 ZIP SHA ee64a956a5ca3a76639880d4ae3121b923e1b2c0ff07e00a05c78785ff7309eb; 50 internal hashes verified. 15 actual Jazzy DDS cases, normal plus 14 negatives. Scan stale .820527s, Odom stale .306865s, tilt .1rad, velocity .26m/s, dish offset .021m, registration .11m; CM inactive response, clock reverse, contact unexpected/unidentified, latest TF original pair expired, invalid pose and odom all detected. No velocity messages published and no actual Nav2 action fixture.
## Additional actual original raw sensor review
Downloaded original run 46369996646 CDR, decoded actual original Scan/Odom/Clock messages offline; 195903 unique clock, 9796 unique odom, 1958 unique scan; no reversal/duplicate in those topics. Active accepted-to-stop snapshot counts 713/1340/1002. Maximum Scan receipt age .452993124s, Odom .156814691s, Clock .090051627s (clock age diagnostic only). Maximum observed v=.168590948m/s, w=.301180422rad/s. Existing freshness/velocity predicates no failure in sampled replay. Raw Odom vs existing A raw_stop: 9653 exact header/value matches, 61 A callback headers absent in independent receiver, no value mismatch; do not infer transport-send completeness. Actual B QA remains strict. Contact CDR and independent live CM graph not proven by this offline sensor analysis.
## LIMITATION / LESSON
Actual DDS fixture is not Gazebo hazard reproduction, real A UUID cancellation/stop proof or process heartbeat. Existing guard unchanged. Next connect observer process with exact real A identity/health and actual physical shadow comparison. No product release.

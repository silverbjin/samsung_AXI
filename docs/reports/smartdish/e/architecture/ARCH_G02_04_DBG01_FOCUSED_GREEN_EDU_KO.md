# ARCH-G02-04 DBG01 집중 검수 GREEN
## WHAT / WHY / AS-IS / PROBLEM
First actual run had zero goal and zero received UI request, and strict B intake size failure. See DBG01 RED report.
## EVIDENCE / ROOT CAUSE
Actual focused CI 46369740801 on a443797d37c2704ebcefe9a263f78c118a44c679. Both jobs completed SUCCESS. Downloaded artifacts 15354395298 and 15353563540, SHA match. Observer-only matched=1, intended=0, ready=false. After intended D appears, matched=2, intended=1, ready=true. D received late-fixture exactly once, not early-fixture. This reproduces volatile DDS late-join loss mechanism, not original run's established root cause.
## TO-BE / HOW
CI UI gate requires intended D, matching count, compatible QoS; separate recorder gzip writes all CDR bytes. Follow-up 9d00337891c40f8acfd099ef15547ee683f7377f adjusts independent review to actual contact_callback_counts key, event-only policy, exact contact source set, bounded logical bytes and 3 successful legs. No product guard change.
## TEST / RESULT
L0 7/7; real DDS plain and gzip exact TF headers; compressed recorder received=2, written=2, dropped=0, COMPLETE. Actual late-subscriber fixture PASS. Product recovery L0 run 46369750393 success. MVP unrelated run cancelled; not qualification. Full live retry justified by two independently tested modifications.
## LIMITATION / LESSON
Focused results not L2 or safety equivalence. Review change needs real archive. Same mission rerun only once after new evidence; no timeout/threshold changes. User acceptance remains HOLD.

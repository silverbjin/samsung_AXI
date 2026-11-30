# G02-05-03 focused IPC GREEN / actual review implementation
## WHAT / WHY / AS-IS
Actual accepted UUID/terminal/stop event channel and independent process health needed before live shadow comparison.
## PROBLEM / EVIDENCE / ROOT CAUSE
DDS 15 fixtures alone do not establish real product identity. Actual G02-04 archive has exact 9 nav events.
## TO-BE / HOW
Nonblocking socketpair, independent writer and receiver thread. New audit matches each of 9 events to original A trace, exact load IDs, every active derived sample, actual read-only CM response, heartbeat sequence/freshness/identity and B result. .3s is proposed shadow heartbeat bound only. Existing guard unchanged.
## TEST / RESULT
Source ce5df05de68f2f28cf85dd9eca4983f672375e2f; run 46374217197 job 141697838286 PASS, 7 IPC + 7 recorder tests, ZIP 15355766400 SHA 4af15fc881fe66d3ba4f09282de51ea5bc50d789dbfde04c1354891ccad6e4a3. Existing raw DDS regression run 46374217078 both PASS, artifacts 15355846324 and 15355612359 downloaded and verified. New review L0 pending. Actual physical run only after focus GREEN.
## LIMITATION / LESSON
Nominal accepted-to-stop shadow comparison cannot prove pre-accept safety, actual negative physical tests or new-fault cancel/stop. Do not activate candidate guard. No owner release. 

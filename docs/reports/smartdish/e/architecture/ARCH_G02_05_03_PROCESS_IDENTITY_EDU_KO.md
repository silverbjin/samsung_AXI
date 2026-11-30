# ARCH-G02-05-03 — 독립 안전 process identity/health 연결 (실행 전)
## WHAT / WHY / AS-IS
G02-05-02 real DDS 15 cases GREEN. Need actual product safety shadow with exact A accepted UUID, terminal and stop receipts. Existing A guard stays enabled.
## PROBLEM / EVIDENCE / ROOT CAUSE
DDS graph and geometry alone do not prove current request/goal identity or observer health. Prior actual Product Session observer was read-only TF only.
## TO-BE / HOW
```mermaid
sequenceDiagram
 participant A as A existing NavigationBoundary
 participant S as Independent safety process
 participant W as Derived writer
 participant H as Parent health receiver thread
 A->>S: accepted actual UUID (nonblocking inherited socketpair)
 S->>W: bounded snapshot queue
 S->>H: active identity heartbeat (nonblocking)
 A->>S: terminal actual UUID/status
 A->>S: stop_verified actual UUID/status
 Note over A,S: No motion authorization from S
```
Existing TF process replaced only in explicit CI safety shadow mode, same tf evidence outputs, actual geometry/contact SHA. Separate writer thread and parent heartbeat receiver thread, exact monotonic event provenance, no action or velocity publication. Recent original registration pending remains distinct, candidate comparison only. Health .3s is a proposed internal shadow receipt bound based on existing Odom freshness; no live threshold or guard change.
## TEST / RESULT
Focused actual local IPC/writer L0 and previous recorder regression queued. Actual product physical run only after focused GREEN. No new live hazard qualification.
## LIMITATION / LESSON
Current identity/heartbeat errors invalidate evidence, not control authority. Need actual physical shadow comparison and actual negative safety/observer fault paths before any live isolation. Existing B QA and original evidence preserved.

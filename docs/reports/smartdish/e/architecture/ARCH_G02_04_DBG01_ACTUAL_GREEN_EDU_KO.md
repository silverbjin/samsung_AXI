# ARCH-G02-04 DBG01 — 실제 물리 재검수 GREEN
## WHAT / WHY / AS-IS
실제 단일 Gazebo 세계에 독립 DDS recorder 및 최신 Pose/TF process를 연결했다. 이전 RED는 UI 요청 수신 없음과 원본 파일 크기 한도 초과였다. DDS intended D discovery 및 gzip writer 집중 검수 후 동일 실제 미션을 재실행했다.
## PROBLEM / EVIDENCE / ROOT CAUSE
Source 50bed6be70f91d415d18b497f854d18f27488aef; run 46369996646; jobs 141684371275 / 141688772991 모두 success. 원본 ZIP 15354387829 SHA b5b569b6dd216e92aaa3d2445767dfe96a915447cc5308ca931eb7c28a3b64e5; TAR 221300c943274c95a549a3809615ee5eee5955322591576c86e627811bc693b8; 129 internal hashes verified by both QA. QA ZIP 15354203202 SHA 3815e005b55ef3bb84333607a3c68e1febdcdbea8a2f669d8bc2d11795b3fd6f. Actual UI transport receipt before click and at publish ready=true matched=2 intended_count=1 (D + raw recorder). Actual raw request exactly one; previous historical failure cause still only hypothesis, current fixes demonstrated effective in this session.
## TO-BE / HOW
```mermaid
flowchart LR
 UI[Actual CI Tk UI] -->|DDS intended-D ready| D[Mission FSM]
 D --> A[Existing ProductRuntime and Safety]
 A --> G[Actual Gazebo + Nav2 + CM]
 G --> R[Raw CDR recorder gzip]
 G --> T[Independent pose TF probe]
 R --> B[Independent observation QA]
 T --> B
 G --> Q[Existing B strict physical QA]
```
기존 safety/stop/timeout unchanged. Raw logical bytes 768475220, gzip file 149338454; TAR expanded 346545479 under existing strict intake limits. 506093 rows received/written, zero queue drops, both children exit0. No claim of publisher-send completeness.
## TEST / RESULT
|leg|UUID|displacement m|AMCL m|stop s|B min clearance m|
|---|---|---:|---:|---:|---:|
|TO_TABLE|c35826ed5be7466d81f29fb1734ec1d8|5.293910|0.032488|1.306638|0.297125|
|TO_RETURN|2470954d160c43df8b7b2f39c0a2ef53|6.523564|0.018464|1.344545|0.398154|
|TO_HOME|7f3d990342ce4e169db12d7b00813a99|2.244907|0.248240|1.416421|0.342401|
All 3 actual SUCCEEDED, no direct velocity publisher, dish IDs 159/164/169 LOAD and UNLOAD ACK, one real CPU PyTorch synthetic forward confidence .7500000596 UNSTABLE, capture dfd33cf1d907449ebba03b9fe0fb9782 RGB SHA b2b6da8f11e68f3d76dd2f930157f8bf11a2e8500b67fee4894be1c75fd1df17; staff test UI approval before TO_RETURN, lifecycle ACK3, clean shutdown. B strict actual physical QA PASS incl 65602 loaded tray steps. Observation integrity PASS.
## Additional read-only original CDR crosscheck
All non-status collection control bodies in raw CDR equal A DDS observer multiset, D emitted control messages and UI request/staff match; 3 actual accepted UUID equal raw terminal UUIDs. All observed dish snapshots match original raw pose bytes numerically (2565/2547/2530). Robot 3481/3491 snapshots match; 10 missing raw headers occurred before mission at sim 17.6–18.15s, no moving-window missing; separate DDS listeners do not prove same receive completeness. No fabricated pose. Current exact TF 3336/3491; 128 missing current during accepted-to-stop windows (TO_TABLE20/TO_RETURN60/TO_HOME48), all missing odom_to_base and composed map_to_base; map_to_odom available during motion. Max robot age .217362s, max within-leg complete TF interval .426388s, max lag to previous complete original query .15 sim s, all loaded dish skew <=.047s. Exact raw edge header 1958 / bracketed 1378 for each edge; no absent bracket. Numeric quaternion component sign differences for odom_to_base need compare sign-invariant rotation, not blindly treat as physical drift. No live guard equivalence from sampled history alone.
## LIMITATION / LESSON
G02-04 PASS (actual product shadow observation integration). G02-05 remains pending: real input safety guard, sticky observation health, CM lease, current registration continuity and actual negative tests; old guard unchanged. No owner qualification or G04 credit; no main merge. Next perform focused G02-05 archive replay and DDS fault checks before new live changes.

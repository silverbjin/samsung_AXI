# TO-BE 설계 후보 — Control / Observation / Verification
상태: PROPOSED / safety split equivalence NOT_RUN. 기존 profile 및 안전 수치 변경 없음.
```mermaid
flowchart TD
 subgraph CP[Control]
 UI[D UI] --> FSM[D recovery FSM]
 FSM --> A[A ProductRuntime / NavigationBoundary]
 FSM --> T[A transfer capture]
 FSM --> C[C independent inference ON only]
 A --> N[Nav2] --> S[CM + Safety Guard] --> G[Gazebo]
 T --> G
 end
 subgraph OP[Observation]
 R[Raw DDS recorder separate node/process]
 J[Historical TF join / writer separate worker]
 R --> J
 end
 subgraph VP[Verification]
 Z[Immutable archive] --> B[B independent QA] --> E[E release decision]
 end
 G -.-> R
 A -.-> R
 FSM -.-> R
 C -.-> R
 J --> Z
 G -->|latest physical inputs| S
```
## Deployment
A owns single executor and exact goal handle; D owns FSM executor; C uses existing verified interpreter process ON only; E safety monitor owns latest safety subscriptions, dedicated executor with bounded nonblocking health interface to A. Observation recorder subscribes independently (DDS, raw header, receipt monotonic, sequence, phase/UUID); writer process/worker consumes bounded immutable records; no control imports/goal pub. B offline process reads sealed original archive; no control outputs. Existing runtime remains authoritative until shadow equivalence and fail-closed negative DDS/physical verification.
```mermaid
flowchart LR
 A[A executor] <-->|explicit typed safety status| S[Safety executor]
 D[D executor] <-->|existing collection schema2| A
 C[C process] <-->|existing capture/AI topics| D
 G[Gazebo / TF DDS] --> S
 G --> R[E recorder process]
 A -. event .-> R
 D -. event .-> R
 R --> W[bounded writer] --> B[offline QA]
```
## AI OFF sequence
```mermaid
sequenceDiagram
 participant D as D FSM/UI
 participant A as A common core
 participant N as Nav2/CM
 participant R as E recorder
 D->>A: TO_TABLE
 A->>N: exact Goal
 N-->>A: terminal + stop evidence
 A-->>D: nav_result
 D->>A: wait10 then LOAD
 A-->>D: physical ACK
 D->>A: TO_RETURN
 A->>N: Goal
 N-->>A: terminal + stop
 D->>A: wait5 then UNLOAD
 A-->>D: physical ACK
 D->>A: TO_HOME
 A->>N: Goal
 N-->>A: terminal + stop
 A-->>D: nav_result COMPLETED
 A-->>R: original receipts throughout
```
## AI ON sequence
```mermaid
sequenceDiagram
 D->>A: same TO_TABLE and LOAD
 A-->>D: actual LOAD_ACK
 D->>A: CAPTURE request
 A-->>D: exact new RGB receipt
 D->>C: AI_CHECK exact IDs/hash
 C-->>D: one predictor receipt
 D->>D: NEEDS_CONFIRMATION / real staff approval
 D->>A: same TO_RETURN, UNLOAD, TO_HOME
```
## Fault sequence
```mermaid
sequenceDiagram
 R->>R: archive queue overflow / join missing
 R-->>B: evidence invalid / sticky error
 Note over A: Continue only if independent safety proven and approved
 S->>A: hazard / missing required input / expired status
 A->>A: lock exact goal and transfer
 A->>N: exact UUID cancel
 N-->>A: terminal + odom dwell
 A-->>D: fail closed
 B-->>E: FAIL/HOLD, never release on missing evidence
```
No observer fault bypass in current runtime. Shutdown requires actual child exit and archive sealing separately. No WSL time/physics research changes.


## v2 구현·검수 경계
위 구조의 Product Core는 기존 A/D 자산을 계승한다. G02-07에서 common session/mode boundary만 연결하고 G03/G04는 기존 OFF/ON 기능의 변경 영향 회귀이며 신규 제품 재구현이 아니다. Safety authority 전환은 별도 동등성 증거 및 승인 없이는 적용하지 않는다. 기존 guard 유지 경로를 baseline으로 명시한다. 실제 OFF/ON per-session strict B 및 G06 Owner 계약은 유지하며 동일 후보 증거는 G05에 계승한다. 개발·검수 우선순위는 개발 명세 v2를 따른다.

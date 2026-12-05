# I5 DDS 전송 방식 독립 컴포넌트 비교

SentinelX job_18fee8fae17b; independent script_job_9d0aec0c4ee94c21865f6a35ca0bb27a. Actual WSL2 installed FastDDS2.14.7, 16 participants each arm, 15 receivers, publisher 250Hz clock /25Hz odom, 8s. No product motion. All message sequences and raw receipts independently verified.

| Arm | All participants discovered | Exact receivers | Clock deliveries | Odom deliveries | DDS loss | New SHM names | UDP sockets |
|---|---:|---:|---:|---:|---:|---:|---:|
| LOCALHOST default | 16 | 15 | 30000 | 3000 | 0 | 128 | 96 |
| SYSTEM_DEFAULT + explicit loopback UDP | 16 | 15 | 30000 | 3000 | 0 | 0 | 64 |

Candidate all 64 observed UDP sockets bound 127.0.0.1. Baseline not all bound loopback (socket observation alone not proof of external traffic). XML SHA b79a5748aad6e86876ca6a601bcfdbafbbb5e5bd7c9a7d61179b0f4305014379. Both arms passed; root cause of original DDS loss not proven; no performance or safety promotion. Existing LOCALHOST scope checks unchanged. Next qualify representative actual-load message mix / higher participant count, not repeat full robot route or change product DDS defaults merely because synthetic test passed. No paid AI calls.

[Evidence](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_dds_transport_component.json)

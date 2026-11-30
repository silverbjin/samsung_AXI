# Requirements to verification
| ID | requirement | source | gate/evidence |
|---|---|---|---|
| R1 | Legacy preserved | PR44 & legacy pin | G05 regression and unchanged blobs |
| R2 | shared A Product core | product_runtime/product_navigation | G03/G04 runtime manifest exact config comparison |
| R3 | hazard + loss fail closed | Witness + common §4 | G02 shadow and actual DDS fault injection, exact terminal/stop |
| R4 | evidence isolation | session sample and PoseWindow | G02 RED/GREEN replay; evidence FAIL/HOLD sticky, no safety bypass |
| R5 | LOAD/UNLOAD physical IDs | ProductTransferController | G03/G04 receipt/raw ECM B strict |
| R6 | ON RGB and inference once | C/D common contract | G04 actual torch + ID/hash receipt; double labeled |
| R7 | staff approval and hard fail | D FSM | G04/G05 actual UI and negative |
| R8 | independent B strict | B evidence QA and E adapter | G03/G04 per-session raw archive, no self-declaration |
| R9 | clean actual child exits | Owner RED report | G05 L2 and G06 Owner |
| R10 | immutable and installed provenance | E bootstrap | G05 pinned proof, G06 actual L3 + approval |
All new gates NOT_RUN. G00 direct source read partial; G01 candidate, no safety policy approval assumed.

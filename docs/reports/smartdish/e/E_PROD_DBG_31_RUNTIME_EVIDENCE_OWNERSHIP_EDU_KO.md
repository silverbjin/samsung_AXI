# E-PROD-DBG-31 — runtime evidence ownership boundary

## 실제 실패
DBG30 af4bcfe7e1b9dc95f3aaa2db37d0a2bd8238ec88, Run 46260484534, Job 141338773105. Kernel.org apt PASS, Docker commit image sha256:ee7d477d80bcfa3b94abaa3ce36f1ea85f32b95489205d88d6dcc708f9470bba. Offline package cmp and archive generation completed before cp failed with Permission denied on evidence/packages.tsv. Container root created that file; host runner attempted redundant overwrite. Cold/QA skipped. Artifact 15310255624 downloaded; ZIP SHA256 fd943d3f094085ccd564a252d744254678d94d597bfc427a69b9d4e6d8f254ab matches registered digest. packages.tsv SHA256 4526a4aa0271eb9adc1bd5e367ee80fbfa2a4a8c76a1ec95db19329456f2c05c matches manifest. Runtime archive itself not uploaded, so its digest is only a recorded value, not independently verified. All ten PR regression workflows passed including Restaurant MVP 46260489601; E L0 and adapter L0 also passed. No claim of permanent S2 fix.

## 최소 수정
Keep original container-written package inventory after existing byte-for-byte cmp; copy only host-created metadata, then independently check all five available metadata hashes in proof directory. No chmod escalation, no product or safety changes. Actual next CI required; no L2 PASS or owner release.

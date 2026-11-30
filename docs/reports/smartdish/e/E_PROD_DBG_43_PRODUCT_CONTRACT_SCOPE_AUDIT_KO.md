# DBG43 — 제품 계약과 추가 전 스텝 접촉 증거의 범위 감사

## 기준
2026-11-30, Owner 승인: 환경 안정화는 기록만, 무한 디버깅 금지, 제품 통합 집중. 최신 feature 4a32ac019406a2b496efc5b386e9e79c3a76aa65 (A product-only 증거 판정 correction, 8/8 offline RED/GREEN). 이전 d2ec6f8 actual synthetic L2+independent QA PASS, ordinary actual3/3 independent2/3. 원본 strict RED 보존.

## 문서 대조 (49b6e802504217d9f998dfcf3f898fe04c1f7c07)
- docs/plans/product_recovery/00_COMMON_CONTRACT_KO.md §5: actual 3 Nav2 UUID, displacement, AMCL, wait/dwell, tray-relative coordinates and count, actual RGB/one inference, approval, CM/clock and clean exit. 매 1ms 접촉쌍 100% 요구 명시 없음.
- 02_A_DEVELOPMENT_SPEC_KO.md A-PROD-03: actual dynamic dishes follow robot, relative pose/vel, count and actual transfer receipts. Fixed attach is not wobble validation. 
- 03_B_DEVELOPMENT_SPEC_KO.md B-PROD-01: read-only actual pose, IDs, hashes, 3 UUID/odom. 
- A_PROD_04_ECM_EVIDENCE_EDU_KO.md: every physics-step observation, positive pairs, no silence as negative proof. B_PRODUCT_PHYSICAL_EVIDENCE_QA_FINAL_EDU_KO.md B-QA-02~04: historical all-step positive support, independent geometry; explicitly no contact force measurement or per-dish force-chain certification. B implementation later requires 100% sampled ground and loaded tray support. This is a stricter evidence condition than original product wording, not proven unnecessary to safety merely because unstated.
- E_PROD_07_SINGLE_WORLD_L2_ACCEPTANCE_EDU_KO.md: original L2 both PASS at 28dd5150..., strict positive support all steps on that run. Preserve prior evidence and existing gate; no retroactive verdict change.

## Actual forensic plan
Exact archive 15346395100, TAR b1034997781e92c9e376d5d039a9ffa1c26da4ab67f7169e63579b130c126ab6, 120 files, source d2ec6f8..., run 46348091290 slot3. Strict QA first must reproduce POSITIVE_SUPPORT. Dedicated isolated script verifies exact B/E file Git blobs, creates a temporary AST function copy of the original B replay with only that one check recorded rather than aborted, continues unchanged other independent checks, restores original function immediately. Diagnostic output explicitly HOLD; not a valid e_independent_qa.json, not consumable by gate. No production A/B/E validator modifications, no physical run. Preserve error on any other gate; no model/private release. CI pending.

## Proposed scope decision, not yet accepted
Keep product safety and geometry unchanged, distinguish original functional acceptance from strict every-step contact completeness as extra physical-evidence criterion. If diagnostic confirms all other checks, record what is supported, no assertion of physical support during unobserved steps. Option A: keep strict repetition as release gate, targeted investigation of contact physics needed (not blind reruns). Option B: explicitly approved scope separation, ordinary functional proof from complete successful actual L2 and existing strict-positive runs; record failed cold3 as additional evidence RED, no retroactive PASS; latest candidate strict per-run validator remains fail closed. User approval for release gate change required; environment track remains excluded.

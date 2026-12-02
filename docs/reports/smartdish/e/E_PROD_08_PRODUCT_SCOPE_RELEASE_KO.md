# E-PROD-08 — Owner WSL2 synthetic integration candidate (2026-11-30)

Owner approved product integration / additional physics research separation. Candidate PIN 4a32ac019406a2b496efc5b386e9e79c3a76aa65, not the current mutable report HEAD. Actual synthetic L2 baseline d2ec6f8b89f7bc423724bec13de9b3aa6a536cea, Run 46348091315 actual + independent QA PASS. Compare baseline to candidate: only A postmission ECM evidence validator strengthened, 2 test/replay files, CI and reports/ledger; B/E QA byte-identical, no motion, physical parameters, C inference, UI, runner or time criterion changes. Candidate Run 46351861557 8/8 focused tests and pinned original RED/GREEN evidence replay PASS, 15/15 hashes. Candidate is 59 commits ahead and 0 behind historical L2 baseline 28dd5150b96ae842bebab1cd2ee1a3ce78cc4a33, within current runner's depth64 fetch. This is evidence-based candidate admission, not a new actual physical run on candidate SHA. Historical cold3 strict FAIL retained.

## Fixed source
| file | Git blob |
|---|---|
| diagnostic wrapper | 40afa5ca9a86d53a879f4c11e76080a9a419e702 |
| diagnostic collector | a16e33a65449d80dcbb63f7ce1cf40b7313f81e1 |
| bootstrap | 193fd47d5b06f61d544184372d5b181e5f35c1e3 |
| owner runner | 5813c0f798f6b08f2b4f290638f971e3e88afb0e |
| A ECM verifier | 0056c6ceb8d9a3ced37dac94cb06263befa939eb |
| B physical QA | edf44791da00011ec8fde60b488520f08e715a3f |
| E independent adapter | 414c38d389ee2d6d75726faf27b65a2a4f998290 |

## One-shot on original WSL2 development PC
Ubuntu 24.04 WSL2 interactive TTY/WSLg, git/curl, no external Python venv. Existing C runtime reused; only absent dependencies with explicit consent. No Windows/NTP/kernel changes. NVIDIA renderer expectation based on last original PC receipt. Do not run from Windows PowerShell or CI.

```bash
PIN=4a32ac019406a2b496efc5b386e9e79c3a76aa65
SCRIPT="$HOME/smartdish_e_product_diagnostic_once.sh"
curl -fsSL --retry 2 \
  "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$PIN/scripts/smartdish_e_product_diagnostic_once.sh" \
  -o "$SCRIPT" \
  && test "$(git hash-object --no-filters "$SCRIPT")" = 40afa5ca9a86d53a879f4c11e76080a9a419e702 \
  && SMARTDISH_E_DIAGNOSTIC_SHA="$PIN" SMARTDISH_E_EXPECT_GPU=NVIDIA \
  bash "$SCRIPT" --integration-test
```

The command verifies the exact Git blob (SHA-1 Git object identity, not SHA256); wrapper independently compares immutable downloaded bytes, owner runner verifies detached checkout and installed bytes. Archive SHA256 generated automatically. If missing packages, only approve YES-E-INSTALL-DEPS if appropriate. Consent YES-E-INTEGRATION-TEST-GO. T03, AI ON, 10/5 sec, actual C threshold SET/GET 0.00/0.00; initiate mission manually. At NEEDS_CONFIRMATION inspect actual tray and RGB, approve only if physical state acceptable, otherwise ABORT. Fixed synthetic UNSTABLE ~0.75 is not trained model or safety assessment. Await HOME COMPLETED and natural cleanup. No manual termination to manufacture PASS.

Expected E_INDEPENDENT_WSL2_SYNTHETIC_PHYSICAL_QA_PASS, E_WSL2_SYNTHETIC_INTEGRATION_CANDIDATE_REVIEW_REQUIRED, E_UNIFIED_DIAGNOSTICS_PACKAGED. Submit the two paths printed by E_UNIFIED_DIAGNOSTICS and E_UNIFIED_DIAGNOSTICS_SHA256 even on failure; review sensitive logs first. Incomplete archive, failure, missing contact evidence or interrupted session is not acceptance; preserve first fault and classify, no blind repeat. No extra clock diagnostics or environmental remediation. No private model loading on this mode; private L3 and main remain HOLD.

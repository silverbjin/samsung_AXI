# PERF07 final education report

# PERF07 final / PERF08 Owner OFF entry (2026-12-01 KST)

## Scope
Actual CI goal 46617840778: admission, L0 21/21, original RED/OFF/ON replay, release candidate, terminal PASS. Delta 46618224591: exact original release artifact/hash and only two-file delta (typed Safety child Owner startup admission plus report), CI predicate equivalence and Owner scope 4/4 PASS. Final receipt artifact 15471222412 SHA256 sha256:35716261aecee247fe4f054eb4595576625ede616d51739a779aeda523f030aa. Native pair baseline 46608279326 retained, no new physical CI. Separate explicit Owner admission for Scan/Pose/startup; original Owner full Contact path, no native Contact projection or threshold relaxation. Old Owner RED exact original local zip recovered through SentinelX and replayed on actual WSL2: transport first failure Windows CRLF/argument quoting; corrected fixed base64 transport and successful conversion. No new robot run, no private upload.

## One-shot OFF (actual local WSL2 GUI/TTY only)
```bash
(
set -Eeuo pipefail
umask 077
PIN=efd51460dd3f35185f2e0df2c5915b1bd268c60d
RAW=https://raw.githubusercontent.com/silverbjin/samsung_AXI/$PIN/scripts
D=$(mktemp -d)
trap 'rm -rf -- "$D"' EXIT
curl -fsSL --retry 2 "$RAW/smartdish_e_g06_diagnostic.py" -o "$D/diagnostic.py"
curl -fsSL --retry 2 "$RAW/smartdish_g06_compact.py" -o "$D/compact.py"
printf '%s  %s\n' c41c2c0d0a8921b2f0d08c99d0a1e58bbe86e5cd1c3bb80334cad5a77506aeb0 "$D/diagnostic.py" 6f28331525cfbdb91e14231d5a1c69bde55c1672dec13e0617261f957b125c81 "$D/compact.py" | sha256sum -c -
env -u LIBGL_ALWAYS_SOFTWARE -u LIBGL_ALWAYS_INDIRECT -u MESA_LOADER_DRIVER_OVERRIDE GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA SMARTDISH_E_EXPECT_GPU=NVIDIA /usr/bin/python3 "$D/diagnostic.py" off-test --pin "$PIN" --bootstrap-sha256 110ce98d63e4a8d35f74b742a843b60e53c15cd76a6f0ae94061282cfd0b8c3e --compact-script "$D/compact.py" --compact-sha256 6f28331525cfbdb91e14231d5a1c69bde55c1672dec13e0617261f957b125c81
)
```
At prompt YES-E-OFF-TEST-GO, user explicitly consents; manually T03 collection in GUI. No model used. Preserve full original and SHA, report compact path and terminal result; strict local QA must pass and original evidence must be reviewed before ON. Synthetic then separate private admission/manual approval. Owner acceptance and main merge HOLD. No automatic user consent or private model dispatch.

## Actual Owner RED replay
Original 135560084 bytes → compact 191319 bytes, 334206 records, original hash retained; bootstrap index6, owner index126. PARTIAL because failed original lacked QA; diagnostic-only success, original product RED retained. Source 6841b481..., run 20261201T004411Z-4415. Details in PERF07_FINAL_OWNER_ENTRY.json. Existing controller Watchdog development remains frozen; no paid AI.


The actual WSL2 GUI mission has not run at this pin. The current handoff is a real user-input boundary, not a CI PASS substituted for Owner acceptance.

#!/usr/bin/env bash
# One WSL2 boot, two explicit diagnostic runs. Each run retains its own receipt.
set -Eeuo pipefail
[[ $# == 1 && "$1" =~ ^[0-9a-f]{40}$ ]] || exit 2
PIN="$1"
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ "$(git rev-parse HEAD)" == "$PIN" && -z "$(git status --porcelain --untracked-files=no)" ]] || exit 2
RELEASE=docs/reports/smartdish/e/performance/MVP_G06_OWNER_DIAGNOSTIC_RELEASE.json
mapfile -t RUNS < <(PYTHONPATH=scripts /usr/bin/python3 - "$RELEASE" <<'PY'
import json, sys
from pathlib import Path
from smartdish_mvp_ecm_ab import REVERSE_SCHEDSTAT, pair
r = json.loads(Path(sys.argv[1]).read_text())
if r.get("local_runtime") != REVERSE_SCHEDSTAT or r.get("local_dispatch_authorized") is not True:
    raise SystemExit("REVERSE_RELEASE_REQUIRED")
arms = pair(r)
print(arms["B_OFF"])
print(arms["A_ON"])
PY
)
[[ ${#RUNS[@]} == 2 ]] || exit 2
STATE="$HOME/.local/state/smartdish-rtf-stage-evidence"
BASE="$HOME/.local/state/smartdish-e-product/$PIN/runs"
[[ -f "$STATE/delegated-d.lock" && ! -L "$STATE/delegated-d.lock" ]] || exit 2
flock -n -x "$STATE/delegated-d.lock" true || exit 2
for RUN in "${RUNS[@]}"; do
  [[ ! -e "$STATE/mvp-ecm-$RUN" && ! -e "$BASE/$RUN" ]] || { echo "ECM_REVERSE_ALREADY_DISPATCHED=$RUN"; exit 2; }
done
for RUN in "${RUNS[@]}"; do
  echo "ECM_REVERSE_ARM_START=$RUN"
  RC=0
  timeout --kill-after=25 1175 /usr/bin/python3 scripts/smartdish_mvp_sentinelx_ecm.py "$PIN" "$RUN" || RC=$?
  DAT="$BASE/$RUN"
  ARM_STATE="$STATE/mvp-ecm-$RUN"
  [[ "$RC" == 0 || "$RC" == 1 ]] || exit "$RC"
  /usr/bin/python3 scripts/smartdish_mvp_ecm_ab_raw.py --tar "$DAT/a04-live.tar.gz" --sidecar "$DAT/a04-live.tar.gz.sha256" \
    --release "$RELEASE" --source "$PIN" --run "$RUN" --clock-ticks "$(getconf CLK_TCK)" --out "$DAT/i1_e_raw_review.json"
  /usr/bin/python3 - "$DAT" "$ARM_STATE" "$PIN" "$RUN" "$RC" <<'PY'
import hashlib, json, sys
from pathlib import Path
dat, state = map(Path, sys.argv[1:3])
pin, run, rc = sys.argv[3:]
report = dat / "i1_e_raw_review.json"
review = json.loads(report.read_bytes())
term = json.loads((state / "terminal_receipt.json").read_bytes())
perf = json.loads((dat / "a04_live/session/architecture_shadow/perf_native.json").read_bytes())
usable = (term["source_sha"] == pin == review["source_sha"] == perf["source_sha"]
          and term["run_id"] == run == review["run_id"] == perf["run_id"]
          and term["exit_code"] == int(rc) and term["consent_entered"] is True
          and int(rc) in (0, 1) and (rc == "0" or "E_LAUNCH_CHILD_EXIT_UNPROVEN" in str(review.get("first_error")))
          and all(review["legs"][leg]["terminal"] == "SUCCEEDED"
                  and review["legs"][leg]["stop_review"] == "RAW_STOP_DWELL_REPLAY_PASS"
                  and review["legs"][leg]["safety_review"] == "DIAGNOSTIC_LIVE_GUARDS_PASS"
                  for leg in ("TO_TABLE", "TO_RETURN", "TO_HOME"))
          and perf.get("scheduler_scope") == "READ_ONLY_GAZEBO_LEADER_SCHEDSTAT"
          and sum(any(p.get("schedstat") for p in s.get("gazebo_leader_schedstat", [])) for s in perf["samples"]) > 10)
print("ECM_REVERSE_ARM_RECEIPT="+json.dumps(dict(source_sha=pin,run_id=run,terminal=term,
      archive_sha256=review["archive_sha256"],raw_review_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),
      native_rtf={k:v.get("rtf",{}).get("native_rtf") for k,v in review["legs"].items()},
      first_error=review.get("first_error"),eligible_for_pair=usable)),flush=True)
if not usable:
    raise SystemExit("ECM_REVERSE_ARM_REVIEW_HOLD")
PY
done
echo "ECM_REVERSE_PAIR_READY_FOR_OFFLINE_REVIEW=$PIN"

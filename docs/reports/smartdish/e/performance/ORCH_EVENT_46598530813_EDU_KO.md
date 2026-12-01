# PERF terminal event automatic continuation

{
  "schema_version": 1,
  "event_key": "46598530813:1:eef14ddc7f058710b84b76f21cf70b96edd7eaff",
  "run_id": 46598530813,
  "source_sha": "eef14ddc7f058710b84b76f21cf70b96edd7eaff",
  "workflow": "smartdish-perf06-startup-retry.yml",
  "route": "DIAGNOSE_READ_ONLY",
  "first_failed_job": "pair / actual-off",
  "jobs": {
    "startup-l0": "success",
    "startup-dds": "success",
    "pair / apt-policy": "success",
    "pair / actual-off": "failure",
    "pair / independent-qa": "failure",
    "pair / actual-on": "skipped",
    "pair / independent-on-qa": "skipped",
    "pair / completion": "success",
    "final": "success"
  },
  "motion_authorization": "NONE",
  "owner_acceptance": "HOLD",
  "terminal_artifact": {
    "id": 15462938783,
    "digest": "sha256:462c6a2fb436348977ab90e9ab81c1215f341607c4fda4a3144bb95f30310bc3",
    "name": "perf06-startup-final-46598530813"
  },
  "controller_run": 46600602666,
  "claim": "success",
  "diagnosis": "failure",
  "dispatch_job": "skipped",
  "status": "DIAGNOSIS_RECEIPT_REVIEW_REQUIRED"
}

No automatic modification of safety code, no product acceptance, no Owner action.

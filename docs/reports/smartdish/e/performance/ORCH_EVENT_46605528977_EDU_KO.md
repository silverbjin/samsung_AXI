# PERF terminal event automatic continuation

{
  "schema_version": 1,
  "event_key": "46605528977:1:db53b0145246d275f1e12d7bc828c8370c28587e",
  "run_id": 46605528977,
  "source_sha": "db53b0145246d275f1e12d7bc828c8370c28587e",
  "workflow": "smartdish-perf06-scan-recipe.yml",
  "route": "DIAGNOSE_READ_ONLY",
  "first_failed_job": "pair / actual-off",
  "jobs": {
    "scan-l0": "success",
    "scan-dds": "success",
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
    "id": 15466950801,
    "digest": "sha256:f1977c48857033e4072195fa2ffe324c9de40e335095062c7a31e681981ab4ab",
    "name": "perf06-scan-final-46605528977"
  },
  "controller_run": 46607023109,
  "claim": "success",
  "diagnosis": "success",
  "dispatch_job": "success",
  "status": "DIAGNOSIS_RECEIPT_REVIEW_REQUIRED"
}

No automatic modification of safety code, no product acceptance, no Owner action.

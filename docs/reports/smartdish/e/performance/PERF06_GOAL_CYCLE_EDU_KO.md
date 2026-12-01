# PERF06 goal cycle

{
  "goal_id": "PERF06_NATIVE_OFF_ON",
  "result": "GOAL_PASS_NATIVE_PERF06",
  "controller_run": 46608212659,
  "product_run": 46608279326,
  "source_sha": "813572337147a885886e8c3ed089b9da57d219dd",
  "used_recipes": [
    "POSE_ORIGINAL_BRACKET"
  ],
  "motion_authorization": "NONE",
  "owner_acceptance": "HOLD",
  "evidence": {
    "decision": {
      "schema_version": 1,
      "event_key": "46608279326:1:813572337147a885886e8c3ed089b9da57d219dd",
      "run_id": 46608279326,
      "source_sha": "813572337147a885886e8c3ed089b9da57d219dd",
      "workflow": "smartdish-perf06-scan-recipe.yml",
      "route": "PERF07_COMPACT",
      "first_failed_job": null,
      "jobs": {
        "scan-l0": "success",
        "scan-dds": "success",
        "pair / apt-policy": "success",
        "pair / actual-off": "success",
        "pair / independent-qa": "success",
        "pair / actual-on": "success",
        "pair / independent-on-qa": "success",
        "pair / completion": "success",
        "final": "success"
      },
      "motion_authorization": "NONE",
      "owner_acceptance": "HOLD",
      "terminal_artifact": {
        "id": 15467738852,
        "digest": "sha256:5b457c47aa280cd4ca11ee1c069abd500613a66af5699cd893830288c9139513",
        "name": "perf06-scan-final-46608279326"
      },
      "pair": {
        "OFF": {
          "id": 15467483629,
          "digest": "sha256:e209f5a51ab45cfc3f527c67610fc64f616a4061525bade3088d26c6f1aef169",
          "name": "perf06-off-qa-46608279326",
          "tar_sha256": "f3c57b5c0129055687360315d34b8f2a34007a7d6720b7e22da6c799c1a6469c",
          "gate": "G03_OFF_PASS"
        },
        "ON": {
          "id": 15467882587,
          "digest": "sha256:c71a5106d692a1d89ba50d8080f68f25531f5d03c27ef6c38462a0f966ee932a",
          "name": "perf06-on-qa-46608279326",
          "tar_sha256": "9517e20a7883532f30f2cd313bdb0a35dbd776be96f21856f1071e1535659c22",
          "gate": "G04_ON_PASS"
        },
        "common": {
          "result": "G03_G04_COMMON_MODE_REGRESSION_PASS",
          "motion_authorization": "NONE"
        }
      }
    },
    "pair_pass": true
  },
  "diagnosis": null
}

Only full strict native pair is goal PASS. Unknown/unregistered safety patch remains blocked, not successful completion.

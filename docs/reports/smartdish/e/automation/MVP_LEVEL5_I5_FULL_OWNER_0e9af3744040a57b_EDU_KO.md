# I5 full Owner terminal

{
  "event_id": "0e9af3744040a57bee1fda0367cf5cb6732310c25feb50d1861ac907860a2aff",
  "kind": "i5_full_owner_terminal",
  "job": "job_6eef9073bea0",
  "claim_id": "MVP_I5_P02_20261205T231351Z-429",
  "run_id": "20261205T231351Z-429",
  "product_commit": "6c7167d01d2790e58ccb11e91f36abbd0da5aedb",
  "source_sha": "0e335e9fbf7b7ecb164ec4056cdcf6e567fdc783",
  "review_sha256": "4a271cf0f70ef5dad9fae1b42265440c8b05d13c203d073ead067a4b12381b41",
  "evidence_sha256": "3d8a6d368fe5df3569c8c0541746df376818ff1ddee757ba4b9bc1a4b9c0fe9a",
  "review": "PASS_P01_CONTACT_NATIVE_DIAGNOSTIC_JOIN",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "P02_SOLVER_AFFINITY_DIAGNOSTIC_REVIEW",
    "native_active_aggregate": 0.6207533410220533,
    "metric": {
      "result": "RTF80_TARGET_NOT_MET",
      "target": 0.8,
      "source_sha": "0e335e9fbf7b7ecb164ec4056cdcf6e567fdc783",
      "run_id": "20261205T231351Z-429",
      "windows": {
        "TO_TABLE": {
          "native_rtf": 0.7014045928025238,
          "steady_rtf": 0.7014015193580347,
          "native_real_to_steady": 0.9999956181574506,
          "sim_ns": 43633000000,
          "real_ns": 62208032921,
          "wall_ns": 62208305508,
          "samples": 618,
          "start_ns": 203438550045,
          "end_ns": 265732508795,
          "covered_start_ns": 203499388474,
          "covered_end_ns": 265707693982
        },
        "TO_RETURN": {
          "native_rtf": 0.5217917540430014,
          "steady_rtf": 0.5217926047884578,
          "native_real_to_steady": 1.0000016304310098,
          "sim_ns": 63743000000,
          "real_ns": 122161761864,
          "wall_ns": 122161562688,
          "samples": 1210,
          "start_ns": 283777331467,
          "end_ns": 405995893497,
          "covered_start_ns": 283816311007,
          "covered_end_ns": 405977873695
        },
        "TO_HOME": {
          "native_rtf": 0.7189787638405192,
          "steady_rtf": 0.7189779747550125,
          "native_real_to_steady": 0.9999989024912188,
          "sim_ns": 51766000000,
          "real_ns": 71999344909,
          "wall_ns": 71999423929,
          "samples": 715,
          "start_ns": 417361381654,
          "end_ns": 489384995739,
          "covered_start_ns": 417366202864,
          "covered_end_ns": 489365626793
        },
        "ALL_ACTIVE": {
          "native_rtf": 0.6237883424973955,
          "steady_rtf": 0.6237882481281737,
          "native_real_to_steady": 0.999999848715958,
          "sim_ns": 178320000000,
          "real_ns": 285866195072,
          "wall_ns": 285866238319,
          "samples": 2826,
          "start_ns": 203438550045,
          "end_ns": 489384995739,
          "covered_start_ns": 203499388474,
          "covered_end_ns": 489365626793
        }
      },
      "scope": "OWNER_NATIVE_RTF_METRIC_ONLY",
      "motion_authorization": "NONE",
      "owner_acceptance": "REVIEW_REQUIRED"
    },
    "effective_qos_verified": false,
    "contact_projection": {
      "receipt": {
        "abi": 1,
        "attempted": 14928,
        "complete": true,
        "contact_counts": {
          "/smartdish/a04/contact/c000": 10514,
          "/smartdish/a04/contact/c001": 0,
          "/smartdish/a04/contact/c002": 0,
          "/smartdish/a04/contact/c003": 0,
          "/smartdish/a04/contact/c004": 0,
          "/smartdish/a04/contact/c005": 0,
          "/smartdish/a04/contact/c006": 0,
          "/smartdish/a04/contact/c007": 0,
          "/smartdish/a04/contact/c008": 0,
          "/smartdish/a04/contact/c009": 0,
          "/smartdish/a04/contact/c010": 0,
          "/smartdish/a04/contact/c011": 0,
          "/smartdish/a04/contact/c012": 0,
          "/smartdish/a04/contact/c013": 0,
          "/smartdish/a04/contact/c014": 0,
          "/smartdish/a04/contact/c015": 0,
          "/smartdish/a04/contact/c016": 0,
          "/smartdish/a04/contact/c017": 0,
          "/smartdish/a04/contact/c018": 0,
          "/smartdish/a04/contact/c019": 0,
          "/smartdish/a04/contact/c020": 0,
          "/smartdish/a04/contact/c021": 0,
          "/smartdish/a04/contact/c022": 0,
          "/smartdish/a04/contact/c023": 0,
          "/smartdish/a04/contact/c024": 0,
          "/smartdish/a04/contact/c025": 4414,
          "/smartdish/a04/contact/c026": 0,
          "/smartdish/a04/contact/c027": 0
        },
        "decoded": 14928,
        "failed": 0,
        "library_sha256": "431c0f81cac6bad3be966696360a8b595ed2fee882c3a3d9a65bf0abe8bcd469",
        "motion_authorization": "NONE",
        "projection_kind": 2,
        "run_id": "20261205T231351Z-429",
        "scope": "P01_WITNESS_NATIVE_CONTACT_V1",
        "source_sha": "0e335e9fbf7b7ecb164ec4056cdcf6e567fdc783"
      },
      "rows": 46439,
      "categories": {
        "GROUND_SUPPORT": 42025,
        "TRAY_DISH": 4414
      },
      "log_sha256": "a428b2f88ec853eceaeb643b5caa676d7e6e87d042bcc5eaee02d158221cfdf6",
      "scope": "ORIGINAL_WITNESS_FIELDS_AND_FULL_HIT_ROWS"
    },
    "solver_affinity": {
      "topology": {
        "scope": "SOLVER_THREAD_ONLY_NO_CPU_RESERVATION",
        "pair": [
          12,
          13
        ],
        "host_pairs": [
          "0-1",
          "10-11",
          "12-13",
          "14-15",
          "2-3",
          "4-5",
          "6-7",
          "8-9"
        ],
        "policy": "SCHED_OTHER_UNCHANGED",
        "other_processes": "UNCHANGED"
      },
      "rows": 213,
      "observed_cpus": [
        12,
        13
      ],
      "active_window_samples": {
        "TO_TABLE": 44,
        "TO_RETURN": 63,
        "TO_HOME": 51
      },
      "scope": "ACTUAL_SOLVER_THREAD_MASK_NOT_CPU_EXCLUSIVITY"
    },
    "next_detail": "I5_P02_SOLVER_AFFINITY_COMPARISON_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}

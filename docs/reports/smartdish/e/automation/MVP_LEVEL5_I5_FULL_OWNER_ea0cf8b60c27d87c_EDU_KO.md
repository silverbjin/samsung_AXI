# I5 full Owner terminal

{
  "event_id": "ea0cf8b60c27d87ced7037d07b72c934411a40e567a926a5bb1a442aa23ebd9f",
  "kind": "i5_full_owner_terminal",
  "job": "job_d1cc2463cf8c",
  "claim_id": "MVP_I5_STEP2MS_BRIDGE_20261206T135352Z-435",
  "run_id": "20261206T135352Z-435",
  "product_commit": "47ae333286bd5f09dfc096ea4a36ba5812b57b81",
  "source_sha": "0b4ebe7e5f004380cf58ca834a1fa893ca0fcf55",
  "review_sha256": "eb67a8eb97d8aedf28666b81e4922728c931aa93b4198a8d26c70ea01b56d8b7",
  "evidence_sha256": "d03b8140910575c8e1483ef67190e203bd7b79ad868dec8b97fecab4847d2631",
  "review": "PASS_P01_CONTACT_NATIVE_DIAGNOSTIC_JOIN",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "STEP2MS_DIAGNOSTIC_REVIEW",
    "native_active_aggregate": 0.9129159152506,
    "metric": {
      "result": "RTF80_METRIC_PASS",
      "target": 0.8,
      "source_sha": "0b4ebe7e5f004380cf58ca834a1fa893ca0fcf55",
      "run_id": "20261206T135352Z-435",
      "windows": {
        "TO_TABLE": {
          "native_rtf": 0.9496076073162957,
          "steady_rtf": 0.9496067270434169,
          "native_real_to_steady": 0.9999990730140828,
          "sim_ns": 44708000000,
          "real_ns": 47080498993,
          "wall_ns": 47080542636,
          "samples": 467,
          "start_ns": 137619356843,
          "end_ns": 184826342488,
          "covered_start_ns": 137708678211,
          "covered_end_ns": 184789220847
        },
        "TO_RETURN": {
          "native_rtf": 0.864628070471046,
          "steady_rtf": 0.86462799078422,
          "native_real_to_steady": 0.9999999078368739,
          "sim_ns": 69864000000,
          "real_ns": 80802373166,
          "wall_ns": 80802380613,
          "samples": 799,
          "start_ns": 202292765561,
          "end_ns": 283161362865,
          "covered_start_ns": 202349355909,
          "covered_end_ns": 283151736522
        },
        "TO_HOME": {
          "native_rtf": 0.9526233333125693,
          "steady_rtf": 0.9526222660321425,
          "native_real_to_steady": 0.9999988796406832,
          "sim_ns": 52164000000,
          "real_ns": 54758264023,
          "wall_ns": 54758325372,
          "samples": 543,
          "start_ns": 294478324306,
          "end_ns": 349366249768,
          "covered_start_ns": 294534215086,
          "covered_end_ns": 349292540458
        },
        "ALL_ACTIVE": {
          "native_rtf": 0.908009530682871,
          "steady_rtf": 0.9080087581335566,
          "native_real_to_steady": 0.9999991491836944,
          "sim_ns": 192120000000,
          "real_ns": 211583682228,
          "wall_ns": 211583862247,
          "samples": 2082,
          "start_ns": 137619356843,
          "end_ns": 349366249768,
          "covered_start_ns": 137708678211,
          "covered_end_ns": 349292540458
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
        "attempted": 10070,
        "complete": true,
        "contact_counts": {
          "/smartdish/a04/contact/c000": 7973,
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
          "/smartdish/a04/contact/c025": 2097,
          "/smartdish/a04/contact/c026": 0,
          "/smartdish/a04/contact/c027": 0
        },
        "decoded": 10070,
        "failed": 0,
        "library_sha256": "431c0f81cac6bad3be966696360a8b595ed2fee882c3a3d9a65bf0abe8bcd469",
        "motion_authorization": "NONE",
        "projection_kind": 2,
        "run_id": "20261206T135352Z-435",
        "scope": "P01_WITNESS_NATIVE_CONTACT_V1",
        "source_sha": "0b4ebe7e5f004380cf58ca834a1fa893ca0fcf55"
      },
      "rows": 33989,
      "categories": {
        "GROUND_SUPPORT": 31892,
        "TRAY_DISH": 2097
      },
      "log_sha256": "e0c4fdeed8025a74d236a084329a0851ce454b012504de54d6840a47007d4767",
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
      "rows": 116,
      "observed_cpus": [
        12,
        13
      ],
      "active_window_samples": {
        "TO_TABLE": 22,
        "TO_RETURN": 35,
        "TO_HOME": 26
      },
      "scope": "ACTUAL_SOLVER_THREAD_MASK_NOT_CPU_EXCLUSIVITY"
    },
    "step2ms_evidence": {
      "expected_step_ns": 2000000,
      "valid_rows": 115163,
      "post_route_malformed_tail": 1,
      "windows": {
        "TO_TABLE": {
          "start": 30830000000,
          "end": 77264000000,
          "count": 23218,
          "first": 30830000000,
          "last": 77264000000,
          "last_iter": 38632
        },
        "TO_RETURN": {
          "start": 91318000000,
          "end": 162782000000,
          "count": 35733,
          "first": 91318000000,
          "last": 162782000000,
          "last_iter": 81391
        },
        "TO_HOME": {
          "start": 170778000000,
          "end": 224700000000,
          "count": 26962,
          "first": 170778000000,
          "last": 224700000000,
          "last_iter": 112350
        }
      },
      "scope": "EXACT_ACTIVE_STEP_AND_ITERATION_CONTINUITY",
      "bridge_partition": {
        "scope": "CONTACT_ONLY_SEPARATE_BRIDGE_V1",
        "source_sha": "0b4ebe7e5f004380cf58ca834a1fa893ca0fcf55",
        "run_id": "20261206T135352Z-435",
        "checked_topics": 46,
        "core_topics": 18,
        "contact_topics": 28,
        "manifest_sha256": "e4b57f1232efc5521fabc3a49cb4d6ba111813abac6afb25e154066e9e4197d9",
        "graph_sha256": "6bfd37e9ea4bbb99066a7f4e905f24e5cb9d27bfdef4856c94c2bb08a3753d97",
        "process_ids": [
          1887,
          1888
        ],
        "product_acceptance": false
      },
      "world_sha256": "c2193e186b9875bda866ddf0f3fb3e3dc387ed17731de2a6dc10f0431f8a5c27",
      "source_sha": "0b4ebe7e5f004380cf58ca834a1fa893ca0fcf55",
      "run_id": "20261206T135352Z-435",
      "native_samples": {
        "TO_TABLE": 467,
        "TO_RETURN": 799,
        "TO_HOME": 543,
        "ALL_ACTIVE": 2082
      },
      "product_acceptance": false
    },
    "bridge_partition": "CONTACT_ONLY_SEPARATE_BRIDGE_V1",
    "next_detail": "I5_STEP2MS_RTF80_OFF_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}

# I5 full Owner terminal

{
  "event_id": "ac39a28e171ce5a200b933215dd569bcf16528957760990ebf3df9fee1b9c7d8",
  "kind": "i5_full_owner_terminal",
  "job": "job_0b8e963c2130",
  "claim_id": "MVP_I5_P04_20261205T234553Z-431",
  "run_id": "20261205T234553Z-431",
  "product_commit": "635d2393d15159cc359df3e0502cdb9cf0b28829",
  "source_sha": "735340a7db0c6eb92bdf9ef0a620ed7ff1218893",
  "review_sha256": "dfc3a035fc01790f5fdda09beb6bc48410cdf004fdbbbbbacc3ac981d119a0a2",
  "evidence_sha256": "157c4f2047472f63775080696f10b515e32980f6e55855c64ff47190b229462c",
  "review": "PASS_P01_CONTACT_NATIVE_DIAGNOSTIC_JOIN",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "P04_LAUNCH_PARTITION_DIAGNOSTIC_REVIEW",
    "native_active_aggregate": 0.6193380990652734,
    "metric": {
      "result": "RTF80_TARGET_NOT_MET",
      "target": 0.8,
      "source_sha": "735340a7db0c6eb92bdf9ef0a620ed7ff1218893",
      "run_id": "20261205T234553Z-431",
      "windows": {
        "TO_TABLE": {
          "native_rtf": 0.6935024401723364,
          "steady_rtf": 0.6935025157634225,
          "native_real_to_steady": 1.0000001089990196,
          "sim_ns": 43971000000,
          "real_ns": 63404246983,
          "wall_ns": 63404240072,
          "samples": 630,
          "start_ns": 404878575106,
          "end_ns": 468453292419,
          "covered_start_ns": 404954689976,
          "covered_end_ns": 468358930048
        },
        "TO_RETURN": {
          "native_rtf": 0.5208817152714659,
          "steady_rtf": 0.520874559125627,
          "native_real_to_steady": 0.9999862614762063,
          "sim_ns": 62789000000,
          "real_ns": 120543682297,
          "wall_ns": 120545338412,
          "samples": 1194,
          "start_ns": 486380726145,
          "end_ns": 607062352373,
          "covered_start_ns": 486461886568,
          "covered_end_ns": 607007224980
        },
        "TO_HOME": {
          "native_rtf": 0.7080780085830711,
          "steady_rtf": 0.7080863298800883,
          "native_real_to_steady": 1.0000117519495257,
          "sim_ns": 57179000000,
          "real_ns": 80752402005,
          "wall_ns": 80751453018,
          "samples": 802,
          "start_ns": 618190894412,
          "end_ns": 699046340526,
          "covered_start_ns": 618245767632,
          "covered_end_ns": 698997220650
        },
        "ALL_ACTIVE": {
          "native_rtf": 0.6213385369237018,
          "steady_rtf": 0.6213386872341825,
          "native_real_to_steady": 1.0000002419139837,
          "sim_ns": 182700000000,
          "real_ns": 294042601807,
          "wall_ns": 294042530674,
          "samples": 2907,
          "start_ns": 404878575106,
          "end_ns": 699046340526,
          "covered_start_ns": 404954689976,
          "covered_end_ns": 698997220650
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
        "attempted": 14918,
        "complete": true,
        "contact_counts": {
          "/smartdish/a04/contact/c000": 10681,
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
          "/smartdish/a04/contact/c025": 4237,
          "/smartdish/a04/contact/c026": 0,
          "/smartdish/a04/contact/c027": 0
        },
        "decoded": 14918,
        "failed": 0,
        "library_sha256": "431c0f81cac6bad3be966696360a8b595ed2fee882c3a3d9a65bf0abe8bcd469",
        "motion_authorization": "NONE",
        "projection_kind": 2,
        "run_id": "20261205T234553Z-431",
        "scope": "P01_WITNESS_NATIVE_CONTACT_V1",
        "source_sha": "735340a7db0c6eb92bdf9ef0a620ed7ff1218893"
      },
      "rows": 46953,
      "categories": {
        "GROUND_SUPPORT": 42716,
        "TRAY_DISH": 4237
      },
      "log_sha256": "67481acf54dd4cb71cdd8bd89bac727cadcbf45d204d7e2d5f97fb83cab12811",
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
      "rows": 218,
      "observed_cpus": [
        12,
        13
      ],
      "active_window_samples": {
        "TO_TABLE": 44,
        "TO_RETURN": 63,
        "TO_HOME": 58
      },
      "scope": "ACTUAL_SOLVER_THREAD_MASK_NOT_CPU_EXCLUSIVITY"
    },
    "launch_partition": {
      "config": {
        "scope": "LAUNCH_CHILD_LEADERS_EXCLUDE_SOLVER_PAIR",
        "prefix": "/usr/bin/taskset -c 0-11,14-15",
        "server_prefix": "/usr/bin/taskset -c 0-15",
        "excluded": [
          12,
          13
        ],
        "host_wide_reservation": false,
        "owner_process_mask": "UNCHANGED"
      },
      "expected_child_mask": [
        0,
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        9,
        10,
        11,
        14,
        15
      ],
      "child_pids": {
        "parameter_bridge": [
          1981
        ],
        "rviz2": [
          1987
        ],
        "controller_server": [
          2219
        ],
        "planner_server": [
          2221
        ],
        "collision_monitor": [
          2227
        ]
      },
      "gui_pids": {
        "1979": [
          0,
          1,
          2,
          3,
          4,
          5,
          6,
          7,
          8,
          9,
          10,
          11,
          14,
          15
        ]
      },
      "active_window_samples": {
        "TO_TABLE": {
          "parameter_bridge": 33,
          "rviz2": 33,
          "controller_server": 33,
          "planner_server": 33,
          "collision_monitor": 33,
          "gazebo_gui": 33
        },
        "TO_RETURN": {
          "parameter_bridge": 68,
          "rviz2": 68,
          "controller_server": 68,
          "planner_server": 68,
          "collision_monitor": 68,
          "gazebo_gui": 68
        },
        "TO_HOME": {
          "parameter_bridge": 43,
          "rviz2": 43,
          "controller_server": 43,
          "planner_server": 43,
          "collision_monitor": 43,
          "gazebo_gui": 43
        }
      },
      "scope": "ACTUAL_PROCESS_LEADER_MASK_NOT_HOST_RESERVATION"
    },
    "next_detail": "I5_P04_LAUNCH_PARTITION_COMPARISON_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}

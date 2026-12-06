# I5 자동 후속 비용 분석

{
  "scope": "BOUND_READ_ONLY_ARCHIVE_BUDGET_NOT_PRODUCT_FORECAST",
  "event_id": "19b68374006c14afbaad37fe3f09b76683cc9072768d824303db93031d543d5e",
  "original_run": "20261205T004811Z-306026",
  "current_all_active": 0.47527250063813165,
  "matched_legs_sim_s": 170.471,
  "matched_legs_real_s": 361.596783104,
  "target_matched_legs_wall_s": 213.08875,
  "nonreturn_real_s": 178.844843108,
  "return_wall_budget_if_other_legs_unchanged_s": 34.24390689200001,
  "return_required_rtf_if_other_legs_unchanged": 1.8826706953540204,
  "return_wall_ms_per_step": 2.8346818674732432,
  "return_server_main_cpu_ms_per_step": 2.1682953311617803,
  "target_wall_ms_per_step": 1.25,
  "optimistic_return_rtf_if_lcp_increment_removed": 0.37009901329773015,
  "optimistic_return_rtf_if_group_increment_removed": 0.40848822461255324,
  "contacts": {
    "/smartdish/a04/contact/c000": {
      "received": 64469,
      "cdr_bytes": 112143260
    },
    "/smartdish/a04/contact/c025": {
      "received": 64469,
      "cdr_bytes": 110848876
    }
  },
  "observed_contact_cdr_bytes_per_step_lower_bound": 3458.851186598418,
  "classification": "MULTIPLE_LEGS_AND_SERVER_NON_LCP_COST_REQUIRED",
  "next_detail": "MEASURE_MATRIX_ASSEMBLY_IMPULSE_AND_GAZEBO_CONTACT_SERIALIZATION",
  "dispatch_authorized": false,
  "product_acceptance": false,
  "physical": "HOLD",
  "ai_calls": 0
}

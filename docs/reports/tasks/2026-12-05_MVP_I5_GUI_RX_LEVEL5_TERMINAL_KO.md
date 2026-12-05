# I5 GUI RX 실제 종료 및 후속 준비 Level5 실증

- 실제 A job_acf021122cee 실패 원본(10000 ECM, trace tail HOLD) 보존; B-only job_4c1d4a3e6e17 진단 성공 및 server -11 기록. 독립 원본 prefix 검수 후 제품 원장 두 claim closed. 제품 PIN 310ef82689314c966aba6a4abad1b15aa24367c1.
- 47491332265 실제 workflow에서 B claim 및 evidence identity JOIN, controller terminal close 및 후속 FULL_OWNER_ACTUAL_PHASE_SERVER_PROBE_AND_SCHEDULER_ADMISSION 읽기 전용 준비를 atomic commit. 47491503399 실제 재전달은 DUPLICATE_NOOP, 양쪽 HEAD 불변. Artifact ZIP 및 ACK hash 독립 검증. 최초 workflow dispatch는 명시적 호출; SentinelX 종료 자체의 autonomous push/후속 실제 local dispatch 미검증.
- WSL2 /proc/thread-self/schedstat 자체 preflight에서 busy 200ms 동안 runtime 196.783ms, wait 0.061ms 증가 관측, thread CPU 200.091ms. sched_schedstats sysctl은 없으나 schedstat 값이 증가한다는 범위 한정 근거. 실제 제품 스레드 wait/CPU 경계는 다음 검수, 설정 변경 없음.
- 기존 전체 RTF47.53%, 최종 인수 HOLD, 새로운 제품 성능 개선 없음. 진단 적재 RTF72.92%, full Owner 미실행. 현재 claim/job 없음. 추가 유료 AI API 호출 없음.

```json
{
  "event_id": "e72d7fc37c48ef60441235a1ee7ef1af29e0726879d24d361477baf7b593a898",
  "product_commit": "310ef82689314c966aba6a4abad1b15aa24367c1",
  "receiver_source": "d14a75bd87cbc53273186275efbabaf4fc4fee4c",
  "first": {
    "run_id": 47491332265,
    "artifact_id": 15920433402,
    "zip_sha256": "8c3dd6f1aeb004097e4f30bb59dab9ea8b3335a1325cfd36497daf49980ae65b",
    "ack_sha256": "8058376f7a7cea81422e32f2a70a243f6784e12e82c62e70c40f47a986a1e98e",
    "state": "I5_GUI_RX_TERMINAL_CLOSED_NEXT_PREPARED",
    "controller_commit": "51fb1629c5fe6d20be79f89d7cbcce5c72712bf7"
  },
  "duplicate": {
    "run_id": 47491503399,
    "artifact_id": 15920403691,
    "zip_sha256": "bbd4728a9cb5148f4075e2e6f05215c3fb4bea8039705da581aee5df8da400b5",
    "ack_sha256": "baaea433155b5cdf53090e88c4ac7b8a39d926b0ec15801b8cb2413ed718eca5",
    "state": "DUPLICATE_NOOP",
    "both_heads_unchanged": true
  },
  "producer_dispatch": "EXPLICIT",
  "automatic_terminal_close": "PASS",
  "automatic_read_only_next_preparation": "PASS",
  "automatic_local_dispatch": "NOT_VERIFIED",
  "scheduler_preflight": {
    "job": "script_job_7c7af411af7a467aa32874cb72f0ea53",
    "affinity_cpus": 16,
    "thread_cpu_delta_ns": 200090932,
    "schedstat_runtime_delta_ns": 196783345,
    "schedstat_wait_delta_ns": 61002,
    "schedstat_timeslices_delta": 4,
    "sysctl_sched_schedstats": "ABSENT",
    "scope": "LOCAL_SELF_TEST_ONLY_NOT_PRODUCT"
  },
  "physical": "HOLD",
  "raw_trace_tail": "HOLD",
  "product_acceptance": false
}
```

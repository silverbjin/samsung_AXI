# I5 Level 5 종료 이벤트 실증 보고서 (2026-12-05)

- 제품 원장: 478c83ba4aded64f50479ee8ecca2558f15ca214
- 최초 ACK 시 자동화 원장: c15219b3572fae22661f467b9a597dca75ed3368
- 이벤트: 5b63828d7d6330eac18211ba9250db33b5841c13f2a0735e423906953d9e7fde

기존 Level 5 receiver의 진단 전용 분기를 실제 workflow_dispatch로 검증했다. 독립 검수된 I5 원본 결과의 해시와 제품 원장에 기록된 HOLD를 보존하며, 자동화 원장에 동일한 진단을 기록했다. 최초 ACK의 ZIP/receipt SHA256을 재검증하였다. 새로운 receiver run으로 같은 이벤트를 다시 전달하여 DUPLICATE_NOOP 및 양쪽 HEAD 불변을 검증했다. 동일 실험을 반복하지 않았다.

| 검증 | 결과 |
|---|---|
| 최초 receiver | PASS — 47477019400 |
| 재전달 receiver | PASS — 47477265875 |
| 원장 commit 후 ACK 전 복구 | 단위 테스트 PASS |
| 실제 프로세스 강제 종료 후 자동 복구 | NOT_RUN |
| SentinelX 신규 종료 → 자동 전달 → 실제 후속 실행 | NOT_VERIFIED |
| 제품 물리 인수 및 RTF80 | HOLD |

현재 이벤트는 직접 확보한 진단 결과의 mirror이며 새로운 제품 작업 dispatch 권한이나 최종 인수 권한을 부여하지 않는다. 다음은 Solver 자식 함수별 계측, 지지 접촉 증거 검토, 계측 오버헤드 검증이다. 기존 RTF/STOP/안전 계약 유지. 유료 AI API 미사용.

```json
{
  "scope": "DIAGNOSTIC_ONLY",
  "event_id": "5b63828d7d6330eac18211ba9250db33b5841c13f2a0735e423906953d9e7fde",
  "product_commit": "478c83ba4aded64f50479ee8ecca2558f15ca214",
  "controller_ack_commit": "c15219b3572fae22661f467b9a597dca75ed3368",
  "first": {
    "run_id": 47477019400,
    "artifact_id": 15913689644,
    "zip_sha256": "0dd176fdb61be631e229bf599c034ac0cdab6477bf885364094bfcc4fbdbca75",
    "receipt_sha256": "d3e04e4f8593313af24f8a2624037193587c43ba2ce7297a5bb7041a376dd09d",
    "state": "I5_DIRECT_REVIEW_MIRRORED"
  },
  "duplicate": {
    "run_id": 47477265875,
    "artifact_id": 15913839890,
    "zip_sha256": "079b8182dfb349b99260fc0b6a1ef4aec7af97e57908b45b59dbd414e662d450",
    "receipt_sha256": "038cbf99505d3adab08ebd7d2702c31f58112f7974ce3c8ee6e49e990555fa54",
    "state": "DUPLICATE_NOOP",
    "both_heads_unchanged": true
  },
  "restart_after_commit_before_ack": "UNIT_TEST_PASS",
  "fresh_receiver_redelivery": "ACTUAL_PASS",
  "crash_injection_live": "NOT_RUN",
  "automatic_producer_dispatch": "NOT_VERIFIED",
  "actual_successor_dispatch": "NOT_VERIFIED",
  "physical": "HOLD",
  "product_acceptance": false,
  "dispatch_authorized": false
}
```

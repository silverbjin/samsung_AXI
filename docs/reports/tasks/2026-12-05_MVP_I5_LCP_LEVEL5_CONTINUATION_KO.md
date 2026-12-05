# I5 LCP 종료 JOIN → 서버 비용 예산 후속 자동 실행 실증

- 제품 증거 PIN: dbd806c4036e9b1237c330ad8285254c7c1c0abd, 최초 controller PIN: 23421d40ddb4f8746b22e69889ebf1e9d409eb06
- 실제 47482693191: 독립 증거 JOIN 성공, 후속 비용 예산 분석 step 자동 실행 및 각각 원장 커밋, artifact ZIP/receipt SHA 재검증. 47482819592: 두 단계 모두 DUPLICATE_NOOP, 양쪽 HEAD 불변. 최초 receiver dispatch는 명시적 실행, SentinelX 자동 push/후속 로컬 dispatch는 미검증.
- 회복 단위 테스트 4개 PASS(중간 join만 완료된 원장 재실행 → next seal 포함). 실제 강제 중단 검수와 product HEAD가 이동한 뒤 오래된 event 재전달은 미검증. 현재 receiver는 exact product HEAD를 요구하여 fail-closed.
- 후속 예산: 기존 TO_RETURN Native 35.28%, 실제 step wall 2.835ms, 목표 1.250ms. 낙관적 LCP 증가분 제거 가정 37.01%, 그룹 증가분 제거 가정 40.85%; 직접 제품 성능 효과가 아님. 다른 legs 변경 없음 가정 TO_RETURN 필요 RTF188.27%로 1x cap 아래 목표 불가. 원본 c000/c025 CDR lower bound 3458.85bytes/step.
- 이어서 별도 신규 SentinelX 실제 Gazebo system 경계 진단까지 직접 JOIN했다. 제품 증거 PIN 7b49c6ee1fa352d940c32f740317fe9d856edcb0. Physics::Update 176.826/657.335μs, DART World 118.760/556.647μs. Clock/물리 HOLD 보존, ROS bridge·구독자 없는 범위. 이번 최신 진단은 직접 수동 mirror이며 자동화 검증과 혼동 금지. 다음 세부 작업: MATCHED_SUBSCRIBER_CONTACT_SERIALIZATION_AND_LCP_ASSEMBLY_CPU_RAW_CLOCK. 원장 상태 READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION 유지. 유료 AI API 호출 없음.

```json
{
  "event_id": "19b68374006c14afbaad37fe3f09b76683cc9072768d824303db93031d543d5e",
  "product_proof": "dbd806c4036e9b1237c330ad8285254c7c1c0abd",
  "initial_controller_pin": "23421d40ddb4f8746b22e69889ebf1e9d409eb06",
  "first": {
    "run_id": 47482693191,
    "artifact_id": 15916388450,
    "zip_sha256": "a52568f3444f89c702ae384c475163c1f3ca334493d209c406e1a375879f6c75",
    "ack_sha256": "0dd22dfb6dade00723db3836e714c6a3e7b3f739a375bee5c141abf569005e51",
    "next_sha256": "80cdf3f738ba9122b91768093feac61dddde3c490477c9d4adef9f368b83abc8",
    "ack": "I5_LCP_MIRRORED",
    "next": "I5_BUDGET_AUTO_EXECUTED",
    "join_commit": "2fc2050eb8d661c55f33e3d0f114147e32a7c163",
    "next_commit": "1ef0457e545c3cc7d11f970251556a2f53e7f2ca"
  },
  "duplicate": {
    "run_id": 47482819592,
    "artifact_id": 15915999003,
    "zip_sha256": "3e8e070146e7caf2f871bf6e709942bde11f5d32f2418cd4a0abb39a242b9098",
    "ack_sha256": "2e33e50cf542e54998bd2ed8ea77e1e3388798f39aa625e6673c3eaeb85f6707",
    "next_sha256": "314ea669ccc4afd150ac71fecef0143c7f74b585826369cdf218ae6fe6bfebc5",
    "ack": "DUPLICATE_NOOP",
    "next": "DUPLICATE_NOOP",
    "both_heads_unchanged": true
  },
  "restart_between_join_and_next_unit": "PASS",
  "actual_crash_injection": "NOT_RUN",
  "duplicate_after_product_advance": "NOT_QUALIFIED_EXACT_PRODUCT_HEAD_REQUIRED",
  "automatic_producer_dispatch": "NOT_VERIFIED",
  "automatic_read_only_successor": "ACTUAL_PASS",
  "automatic_local_dispatch": "NOT_VERIFIED",
  "physical": "HOLD",
  "product_acceptance": false
}
```

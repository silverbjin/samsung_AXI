# P1 GUI 정지 적재 비교 — 실제 종료 독립 JOIN

- source 72f660d20bea98d4ff57dbacf289123d42807d35; reviewer c3eed4455af577d66e7d124181bdf9bd5ecf497a; SentinelX job_fbddcd55483c, 2026-12-02T23:08:48.376805+00:00, 199.26s, exit0.
- state SHA256 939ecc2afb24fa425fb21bbf219e1036f7118da136544a57b7511526d50cbd5c; 42개 원본 파일 SHA 재계산 일치, 독립 Native/ECM 재생, normalized world 동일. 단위 테스트 runtime 4/4, reviewer 3/3. 기존 제품 B 최종 QA가 아닌 정지 진단.

| arm | RTF | Native samples | ECM steps | 물리 | 종료 |
|---|---:|---:|---:|---|---|
| B1_LOADED | 83.4468% | 242 | 20233 | PASS | RED |
| A1_EMPTY | 99.9657% | 202 | 20218 | PASS | RED |
| A2_EMPTY | 99.9183% | 202 | 20204 | PASS | RED |
| B2_LOADED | 75.3444% | 268 | 20249 | PASS | RED |

빈 상태 평균 99.9420%, 적재 평균 79.3956%, 차이 20.5464%p. 적재 반복 drift 8.1024%p > 3%p gate; HOLD_DRIFT_OR_EFFECT. 양쪽 적재에서 차이 방향 반복, 정지 적재 비용 가설은 강화되지만 효과 크기 승인 불가. 적재 40,482 ECM steps 양성 tray 지지, 로봇 위치 변화 0m, 최대 dish center 4.164mm 미만, 3개 독립 동적 식기. 네 arm 모두 shutdown 후행 ECM malformed 1행, RED 유지. 제품 sensor 및 안전 변경 없음.

P2는 동일 실패 반복 대신 read-only thread CPU/wait 및 observer pose transport 옵션의 진단적 분리, 계측 비용 대조로 drift/solver/serialization 가설을 좁힌다. no motion, fixed 640×480. 정확한 solver 시간은 thread attribution 없이 추정 금지. 최종 인수 및 main merge HOLD.

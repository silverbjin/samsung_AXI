# R02 — UI 지속형 Executor 후보
실제 RecoveryView 동일 루프에서만 기존 spin_once와 지속형 Executor를 비교한다. CPU time, 호출수, native RTF를 기록. 실제 제품 UI 이벤트 기록 I/O와 active status 렌더링 최적화는 아직 미구현이며 본 비교가 제품 성공을 대체하지 않음.

## UI 우선 개선 — R02 제품 OFF UI 후보
실제 UI source: 10ms loop에서 global spin_once 5회/loop, 모든 status마다 전체 JSON 재작성. 기존 동일 callback 순서/timeout0/loop sleep .01 유지, PersistentSafetyExecutor 최초 등록/종료 해제. 모든 event와 monotonic timestamp를 append JSONL에 즉시 flush, publish 이전 기록 순서 유지. 종료 시 기존 ui_events.json exact structural parity atomic snapshot; partial JSONL은 실패 증거. UI loop count/spin count/process CPU/wall 기록. 이전 승인, request gate, abort, 상태 처리/AI OFF 범위 변경 없음. 기존 제품 UI에 후보 반영, 실제 Tk 및 RTF 미검수. 단위시험 및 1000 status synthetic I/O 비교 신규 추가. R01 도구 안전 차단은 사용자 승인 UI가 반환되지 않은 것으로 재시도·우회하지 않음. 기존 R08 CI job success 확인, artifact 독립 JOIN pending. 

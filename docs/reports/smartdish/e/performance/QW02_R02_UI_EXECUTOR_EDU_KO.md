# R02 — UI 지속형 Executor 후보
실제 RecoveryView 동일 루프에서만 기존 spin_once와 지속형 Executor를 비교한다. CPU time, 호출수, native RTF를 기록. 실제 제품 UI 이벤트 기록 I/O와 active status 렌더링 최적화는 아직 미구현이며 본 비교가 제품 성공을 대체하지 않음.

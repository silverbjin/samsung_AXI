# MVP G01 Pose 첫 장애 — 기존 Copilot Worker 연결
- 실제 RED 47250693994 / receiver 47252659902, FAULT seq313, Pose 161(FIRST1 NEW160), TF_WAIT141, adopted36, latest28.20s, query27.95s, last27.90s, gap300ms, pending6/32. Odom28.18s scan28.10s. 정확한 TF edge/스케줄링 원인은 미확정.
- 기존 IsolatedTFIngress와 동일 Buffer/정확 timestamp/QoS/health/cleanup 재사용, MVP_LIGHT native CI 전용 후보. 기존 RTF06 OFF admission 및 QA_FULL 불변. 기존 guard250ms·age0.5s·queue32·STOP/CM/Nav2/물리 수정 없음.
- 기존 bounded Copilot Worker CLI1.0.117, one push/attempt/slot, 사용자 12/03 무과금 attestation 사용(독립 billing telemetry 없음), paid fallback 금지. 실제 source/receiver raw JOIN 및 HEAD 확인 뒤 모델 1회만. 정확한 두 삽입을 독립 fresh checkout에서 검증하며 임의 모델 코드 실행 금지. 후보 artifact만; product publish/native 재검수는 결과 확인 후.
- NEXT WAIT_MVP_POSE_COPILOT_CANDIDATE_REVIEW; 제품/Owner/실제 자동 복구 cycle HOLD.

# I3-C/I4 ECM 종료 꼬리 잘림과 물리 증거 범위

- 증상은 원본의 엄격 물리 판독에서 발생한 `ECM_TICK_TRUNCATED_OR_OVERFLOW`입니다. 전체 주행과 STOP 독립 검수는 PASS였습니다. 실행 PIN `5bdaa70b2b133dc02ea644912f817b33e6c02169`, Run `20261205T004811Z-306026`, SentinelX `job_4ea230b23e61`.
- 확인된 원본의 216,765번째 행은 38필드 계약에서 11필드만 남았습니다. 행 시각은 216.764 Sim-s이고 마지막 주행 종료는 211.943 Sim-s입니다. 그 앞의 216,763개 데이터 행은 유효합니다. Gazebo 자체 종료 중 segmentation fault를 원본에 보존했습니다. 관측으로는 잘림이 주행 종료 이후임을 확인했으며, 종료 오류가 쓰기를 중단시킨 직접 원인은 별도 계측하지 않았습니다.
- 기존 `smartdish_qw_to_return_p3_review.ecm_copy`의 범위 검증으로 이 행 하나만 별도 사본에서 제외했습니다. `smartdish_a04_ecm.verify_ticks`와 `smartdish_b_product_evidence_qa.replay`를 그대로 적용했습니다. 이 방법은 이미 끝난 주행을 반복하는 비용을 피하면서 주행 중 데이터의 연속성과 지지 증거를 검증합니다. 위치·접촉 임계값과 원본을 수정하지 않았습니다.
- 사본으로 재검수한 세 구간에서 지면 지지 누락 0건, 적재 구간 트레이 지지 65,317/65,317, 독립 B 재생 PASS입니다. 원본 꼬리 무결성은 HOLD로 남깁니다. [원본 검수 결과](../smartdish/e/performance/evidence/mvp_i3_preparation/route_20261205T004811Z-306026_terminal.json) · [사본 검수 영수증](../smartdish/e/performance/evidence/mvp_i3_preparation/route_20261205T004811Z-306026_ecm_derivative_review.json) · [작업 보고서](../tasks/2026-12-05_MVP_I3_C_I4_ACTUAL_ROUTE_KO.md)

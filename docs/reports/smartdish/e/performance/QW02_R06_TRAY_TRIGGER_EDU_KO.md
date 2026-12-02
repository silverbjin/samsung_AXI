# R06 — 트레이 RGB 주파수/trigger
2Hz는 진단 비교용; 최종 제품은 triggered=true, 정지 적재 구간만 trigger. 실제 무트리거 4초 quiet before/after + typed Boolean trigger로 640x480 RGB 921600 bytes 확인하는 fixture 등록. update_rate=0은 매 step 위험이므로 금지. 실제 결과 pending.

## 실제 검수 JOIN
Actual trigger 2/2 quiet before/after and positive RGB; phase gating and ROS integration pending.
[원본 결과 요약](QW02_R_CAMERA_SCREEN_ACTUAL_EDU_KO.md)

## 해상도 변경 후보
사용자 확정 320×280 RGB; 268800 bytes/frame, 640×480의 921600 bytes 대비 70.8333% 감소. PRODUCT_CANDIDATE SDF만 새 해상도, FRONT_OFF 및 기존 baseline/640 trigger 진단은 유지. R08 trace verifier 신규 해상도 엄격 검사, 640 width reject. 실측 640x480 trigger 결과는 과거 증거로 유지. 현재 실제 제품의 A/B/C/D frame contract는 640×480, 새 해상도 runtime 적용은 미완료. 종횡비 변경과 모델 입력 전처리/화각/실제 PNG/stride 검수 필요. 동일 headless ceiling 시험 반복하지 않음. 

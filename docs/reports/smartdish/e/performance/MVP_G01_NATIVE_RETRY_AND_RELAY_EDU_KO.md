# G01 실제 Native retry 결과 및 기존 AUTO08 Relay 계승
- Run 47250693994: APT 통과, 실제 TO_TABLE 처리 중 witness.sample → pending_poses.guard_wait → E_POSE_PENDING_GAP. 원본 ZIP 두 개 SHA/CRC, TAR 전체 109/109 index hash, evidence/route 일치 검수. STOP/cancel 및 cleanup 증거 보존. G01 카메라 통과·원인 확정 아님.
- 기존 AUTO08/U02와 같이 별도 finalizer가 등록된 controller workflow를 explicit dispatch. 새 replay workflow는 이미 끝난 실제 run만 재수집, 재주행 없음. Native 이후 실제 종료에도 동일 relay job 연결. transport claim은 제품 claim 아님.
- 다음: 실제 replay receiver 검수 후 pose first fault의 좁은 분석 및 승인된 계약 등록. 기존 QA/안전/RTF/Owner HOLD 유지. main 변경 없음.

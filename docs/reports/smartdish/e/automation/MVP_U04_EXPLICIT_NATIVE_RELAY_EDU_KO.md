# MVP U04 — AUTO08/U02 실제 Native 종료 Relay 계승
- 기존 등록 workflow 439064943의 mvp_native 별도 분기, 기존 P3/repair 경로 변경 없음. 외부 API/main 불필요.
- Native producer finalizer → create-only transport claim → explicit dispatch → 독립 receiver가 ZIP SHA/CRC, tar index 전체, source/job/attempt/receipt 및 first fault 검증.
- 이전 실패 47250693994를 재생하여 transport 검수 예정. 주행 반복 없음. 실제 live 신규 종료 이벤트·AI repair·제품 승인 미검증. 기존 repair authorization false 유지.

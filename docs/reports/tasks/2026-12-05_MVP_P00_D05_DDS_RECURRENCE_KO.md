# P00 시작 전 DDS 재발 및 D05 후보

- 실제 P00 425: 종료 1, Goal/직접 속도 명령 0, RELIABLE reader에서 DDS reported_lost=2, FIFO 최대 2/256, overflow 0. Callback 477=drained 436+fault 이후 폐기 41. 원본 archive 및 4개 자료 해시 독립 대조 완료.
- RMW publication sequence number 간격 관찰, publisher GID 미노출로 RTPS sequence join 불가. 근본 원인 미확정. FIFO 포화 가설 근거 없음.
- 단일 후보: STOP Odom reader history depth 5→32. 기존 RELIABLE, LOCALHOST, FIFO256, 원본 timestamp, freshness/STOP, DDS loss fail-closed 유지. P00 원본 RED 해시로 1회 승인, 실물/제품 인수 권한 없음.
- P00 실제 주행 및 독립 raw DDS 비교에서 effective requested depth, loss 0, 전체 Goal 및 STOP, 원본 물리 증거 확인 전 개선 판정 금지.

# A03 PoseWindow 좁은 재결합 수정

- run501 실제 transport tap에는 4개 누락 표본이 존재하지만 DDS callback에는 없다. 발행 분모 미측정, 브리지/DDS 원인 확정 불가.
- 마지막 실제 채택 anchor 이후 원본 callback 순서 및 시각으로 suffix replay. 기존 E_POSE_PENDING_GAP 재현, 후보는 수신된 다음 원본 bracket으로 재결합.
- 50ms bracket, 250ms gap, 0.5s age, FIFO·원본 좌표·단조성·식기 재사용 금지 유지. 정식 OFF 적재 구간 한정, 이미 통과한 초기/TF 대기/결합 가능 표본은 건너뛰지 않는다.
- 결합 불가능하다고 확정된 로봇 표본을 채택하지 않는 정책 변경은 명시적으로 기록하며, 해당 원본은 삭제하지 않는다. 후속 완전한 실제 조합과 원본 frontier·gap·freshness 검수 필수. 새 인수 주행 및 정식 QA 전 HOLD.
- 추가 RTF 최적화 및 신규 자동화 없음.

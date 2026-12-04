# P4 Native 주행 DDS 이벤트 장애 분석

B 300019는 TO_TABLE 목표 1개를 실제 승인받았으나 DDS_MESSAGE_LOST 이벤트 발생으로 Native 수신 프로세스가 종료되었다. Native received/committed/Python accepted 모두 16240; QoS 이벤트 1개, 메시지 실제 유실 개수와 토픽은 기존 로그에서 확정 불가. IPC 누락은 관찰되지 않았다. 기존 P3_RUNTIME_P4_OBSERVER_EXIT 경로로 UUID 취소 ACK 및 STOP dwell 1.32149초, 잔류 0, 강제 종료 0. raw archive SHA256 c32642f9c924a7a2dab8e29595dbb079409c9c0ed77096fa64b2df5666eeea03, 내부 135개 파일 해시 검증. QA P3_QA_IDENTITY는 3구간 완료 조건 미충족에 따른 정상 거절. A baseline 보존, 전체 RTF 미판정.

C++ DDS 콜백은 토픽별 정보 없이 공통 예외만 던졌으므로 t/ix를 값 캡처하고 이벤트 종류, total_count, total_count_change, callback_count, steady_ns 및 message_lost의 전체 received/committed를 출력하도록 수정. 기존 예외 및 QoS는 유지. WSL2 C++ Release build PASS, IPC 단위시험 7/7 PASS. 실제 DDS 이벤트 계측 재현 및 원인 해결은 아직 미완료. 다음은 실제 동일 부하의 제한된 수신 재현 또는 원본 기반 이벤트 귀속; 새 주행 검수는 원인 귀속 및 exact qualification 후 결정. 기존 BAAB HOLD, MPPI PARK, ECM RED, 640x480/센서/안전 보존.

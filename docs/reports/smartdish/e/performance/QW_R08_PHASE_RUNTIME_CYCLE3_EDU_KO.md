# QW08 Cycle 3 — 실제 E 제품 경로의 phase-aware OFF 후보

- 기존 640×480 센서 보존 baseline과 trigger 후보를 동일 PIN에서 명시적 모드로 분리. 기본 모드와 AI ON 불변.
- 기존 승인된 WSL2 AI OFF 개발 검수 프로필에서만 opt-in 허용. 시작 RGB gate는 trigger 모드에서만 실제 transport/observer/quiet 확인으로 분리하며 RGB 원본을 합성하지 않음.
- A의 실제 LOAD journal, Nav2 도착 UUID, T03, STOP, CM, 실패/취소 여부를 재검증. 기존 20초 transfer deadline 안에 fresh RGB를 수신하고 독립 DDS observer SHA 일치 후 ACK; 오류 시 기존 fail-closed 경로로 전파. 새 cmd_vel/AI/서비스 토픽 없음.
- 640×480 RGB 원본 및 독립 DDS 관측 trace 보존. DDS reported loss와 관측 coverage 검수는 native GZ 전체 발행 무손실 보증이 아님. 원본 GZ 관측 및 archive 독립 리뷰/동일 조건 비교는 후속 과제.
- 실제 E runtime/RTF 미검증; 일반 인수 verdict를 진단 후보로 제한. ECM RED 유지, 최종 인수 HOLD.

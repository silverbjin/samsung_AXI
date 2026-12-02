# E-PROD DBG22 — first-fault 호출 범위 검토
DBG21 후 소스 재검토 중 session 내부 except의 local import가 motion_gate 호출 이전 초기화되지 않을 수 있음을 발견했다. 모듈 상단으로 import 이동하여 실제 오류가 UnboundLocalError로 가려지지 않게 한다. 이전 SHA 058ddf3의 진행 중 CI는 진단 참고용이며 이 SHA의 합격 증거로 사용하지 않는다. 새 SHA의 L0 및 3-slot CI 필요.

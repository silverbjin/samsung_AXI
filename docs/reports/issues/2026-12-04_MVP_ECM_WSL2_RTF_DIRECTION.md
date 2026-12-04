# ECM OFF에서 WSL2 RTF 개선 미재현

- 상태 OPEN. 첫 검수 불일치는 WSL2 동일 PIN의 TO_TABLE과 TO_RETURN 성능 하락입니다. CI TO_RETURN 52.34%→60.44%, WSL2 TO_RETURN 30.71%→28.01%. 기존 공통 종료 RED E_LAUNCH_CHILD_EXIT_UNPROVEN은 별도 경계로 기록합니다. [분석과 원본 해시](../smartdish/e/performance/MVP_ECM_CI_WSL2_PERFORMANCE_RECOVERY_EDU_KO.md)
- WSL2 DDS 복원 결과 Native와 같은 방향입니다. Recorder 관측 메시지 수도 OFF에서 감소했습니다.
- WSL2 Server 주 스레드의 Wall-s당 CPU-s는 TO_RETURN에서 0.765→0.769였습니다. GUI와 Controller의 관측 CPU가 증가했지만 스케줄러 대기와 함수 비용이 미측정입니다.
- 최소 수정은 진단 빌드에만 적용하는 Observer 함수 타이머입니다. 기존 제품의 주행과 안전 경계는 R05 이후 별도 검수합니다.

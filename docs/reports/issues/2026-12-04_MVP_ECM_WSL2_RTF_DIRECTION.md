# ECM OFF에서 WSL2 RTF 개선 미재현

- 상태 OPEN. 첫 검수 불일치는 WSL2 동일 PIN의 TO_TABLE과 TO_RETURN 성능 하락입니다. CI TO_RETURN 52.34%→60.44%, WSL2 TO_RETURN 30.71%→28.01%. 기존 공통 종료 RED E_LAUNCH_CHILD_EXIT_UNPROVEN은 별도 경계로 기록합니다. [분석과 원본 해시](../smartdish/e/performance/MVP_ECM_CI_WSL2_PERFORMANCE_RECOVERY_EDU_KO.md)
- WSL2 DDS 복원 결과 Native와 같은 방향입니다. Recorder 관측 메시지 수도 OFF에서 감소했습니다.
- WSL2 Server 주 스레드의 Wall-s당 CPU-s는 TO_RETURN에서 0.765→0.769였습니다. GUI와 Controller의 관측 CPU가 증가했지만 스케줄러 대기와 함수 비용이 미측정입니다.
- 최소 수정은 진단 빌드에만 적용하는 Observer 함수 타이머입니다. 기존 제품의 주행과 안전 경계는 R05 이후 별도 검수합니다.
- R04 첫 검수 job_f81579822e7f에서 실제 WSL2 계측 빌드는 완료되었으며 ON_BASE는 ECM_FIXTURE_CLEAN_EXIT에서 중단되었습니다. 12,961 iteration까지 보존된 Native 원본에서 같은 정지 시간창을 회수했습니다. 8,100/8,100 step 지지 및 89.5640% Native RTF를 확인했습니다. 최초 종료 코드는 Receipt에 없으므로 종료는 HOLD입니다. 기존 정지 기준을 재사용하고 계측 ON/OFF만 후속 검수하며, 후속 arm 시작 전 Gazebo 잔류 여부를 확인합니다.
- R04 후속과 R05 정지 GUI 재검의 동일 바이너리에서는 OFF가 각각 +0.79%p, +2.06%p였습니다. 두 조건 모두 Server -11 RED입니다. GUI만 추가한 정지 검수에서 통합 주행의 개선 역전은 재현되지 않았습니다. 해당 통합 주행의 원인은 OPEN을 유지하고 +3%p 미만인 현재 ECM 진단 후보의 제품 승격을 보류했습니다.
- GPU 교차 검수의 Server D3D12 효과는 ECM ON +3.38%p, OFF +1.27%p이며 두 렌더러에서 ECM OFF도 양수였습니다. 정지 범위에서 렌더러 선택만으로 제품의 역전을 재현하지 못했고, 통합 주행의 원인은 OPEN입니다. D3D12 Server 2/2 exit −11과 llvmpipe 2/2 exit 0은 종료 경계의 별도 관측입니다. [GPU 검수](../smartdish/e/performance/MVP_WSL2_GPU_ECM_CAUSAL_REVIEW_EDU_KO.md)
- 통합 원본의 Goal UUID와 101점 경로를 다시 조인했습니다. TO_RETURN OFF는 첫 Sim-s부터 느렸고 10개 진행률 구간 모두에서 스텝이 느렸습니다. +20.645초의 스텝 단가 기여와 −8.901초의 Sim Time 기여가 합쳐져 실제로 +11.744초가 걸렸습니다. 양쪽의 진행 실패·로컬 코스트맵 clear는 각각 1회입니다. TO_TABLE의 지속적인 하락은 진행률 40% 이후입니다.
- 기존 관측에는 Server 주 스레드 runnable 대기와 차단 원인이 없습니다. 실행 순서와 통합 주행의 직접 원인은 OPEN입니다. 첫 재검은 공통 계측의 역순 B_OFF→A_ON 두 arm을 제안하며, 시작 부하와 실제 렌더러를 함께 확인합니다. 신규 검수는 NOT_RUN입니다. [통합 주행 역전 조사](../smartdish/e/performance/MVP_ECM_INTEGRATED_ROUTE_REVERSAL_REVIEW_KO.md)

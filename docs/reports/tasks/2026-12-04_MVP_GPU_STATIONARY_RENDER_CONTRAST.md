# MVP GPU — 렌더 경로 감사 및 정지 비교

- 기준 제품 533390fca5a816b4e82afcf4b2a70ac4edff297b, 자동화 18dee75b4fce2e2f2033c017481c8a2eff2364dc. [기존 ECM 보고서](../smartdish/e/performance/MVP_ECM_CI_WSL2_PERFORMANCE_RECOVERY_EDU_KO.md)
- G0 PASS. 기존 CI·WSL2 Archive 4개 SHA256 재확인. SentinelX 기본 GLX는 llvmpipe, 제품 환경 GLX는 RTX 3060 D3D12. 기존 제품 Archive는 실행 전 확인값과 RViz의 OpenGL 버전을 보존했고 프로세스별 어댑터 이름은 누락했습니다.
- 최소 변경은 기존 정지 Fixture에 Gazebo Server의 Gallium 선택만 바꾸는 경로를 추가하는 것입니다. GUI D3D12, 제품에서 보존한 World/로봇/식기 및 원래 Observer 바이너리를 재사용합니다. 인수 및 주행 권한은 진단 Scope에 포함하지 않습니다.
- Python 컴파일, 기존 ECM 29개 및 Scheduler 3개 테스트 PASS. 실제 WSL2 비교 준비. [CI 기준 ON](https://github.com/silverbjin/samsung_AXI/actions/runs/47261093066), [CI 기준 OFF](https://github.com/silverbjin/samsung_AXI/actions/runs/47263276014)
- G1 job_bd09016b672f에서 ECM ON, 같은 GUI 조건으로 Server D3D12 82.96%, llvmpipe 79.58% Native RTF를 관측했습니다. Gazebo Ogre2 로그 경로의 분리가 적용되지 않아 원본 프로세스·스레드로 대조했습니다. 고정 GUI에서는 D3D12 드라이버 스레드, Server 소프트웨어 arm에서 llvmpipe 작업 스레드 16개를 확인했습니다.
- G2 job_6e15ea14b000의 ECM OFF 정지 GUI에서 Server D3D12 84.41%, llvmpipe 83.14%입니다. Server·GUI 실제 드라이버 환경과 GPU 장치 FD를 기록했습니다. 네 셀의 정규화 World SHA와 각 원본 파일 SHA를 확인했습니다.
- Passive RViz의 첫 종료는 초기화 중 SIGINT로 RCLError/−6이었습니다. 렌더 준비 후 3초간 실행한 범위 한정 재검에서 D3D12·/dev/dxg 증거와 정상 종료 0을 확보했습니다.
- G3 신규 제품 주행 NOT_RUN. 통합 역전 원인은 OPEN, 기존 제품 설정·I2 재개 지점 유지. [교육용 보고서](../smartdish/e/performance/MVP_WSL2_GPU_ECM_CAUSAL_REVIEW_EDU_KO.md)

# A02 정식 2ms 독립 검수 연결

- 기존 B strict replay의 1ms 기본값과 안전·거리·접촉·STOP 조건은 유지한다. 정식 OFF의 경우 release/수동 UI 신원 확인 후 2ms 정확 간격만 사용한다. 물리 step마다 iteration 연속성, 양의 지면/트레이 접촉, 자세/거리 조건을 독립 검사한다.
- 원본 TAR 전체 SHA256 및 내부 해시 인덱스를 검증한 run435에서 2ms B 물리 재생을 실시했다. 이 검수는 역사적 진단 자료의 범위 한정 물리 검증이며 수동 인수로 승격하지 않는다.
- Gazebo 종료 후 불완전한 마지막 행은 전체 활성 구간 이후이며 기존 teardown 정책으로만 허용되는 경우에 한해 검수용 파생본에서 제거한다. 원본 보존, 중간/활성 행 누락 불허.
- 카메라 OFF 0 frame/0 trigger와 실제 SDF·trace 원본, 정식 raw/native/TF/shadow/RTF/MPPI/STOP DDS/bridge 검수 경로를 연결했다. 모든 필수 단계 PASS 이전에는 사용자 인수 불가.
- WSL2 7개 신규 계약 테스트 및 run435 B 물리 원본 재생 PASS. 새 실제 주행 없음. A02 변경 코드 CI 및 exact release 발급은 별도 단계이다.

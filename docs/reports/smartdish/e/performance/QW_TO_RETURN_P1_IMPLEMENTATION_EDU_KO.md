# P1 정지 Empty/Loaded BAAB 구현

P0 원본 A1 world/robot/observer/dish SHA 고정. GUI 단일 Gazebo, 기존 제품 센서 640×480/30Hz 및 5Hz, LiDAR 10Hz, IMU 200Hz 유지. 같은 T03 도착 pose, 동일 원본 static fixture 포함(양쪽 공통), 빈 트레이와 실제 3개 dynamic dish만 비교. Nav2·ROS motion bridge 없음. LOAD 이후 warmup 10 sim s, 측정 20 sim s 이상, 80 samples 이상, clock agreement 및 ECM 1ms coverage, positive ground/tray support, distinct IDs, dish center/tilt/z 기준 적용. 종료 RED는 별도 보존, 새 shutdown 개발 금지. 3pp effect/drift gate. 진단 전용, 전체 제품 인수 아님. 실제 실행 및 검수 대기.

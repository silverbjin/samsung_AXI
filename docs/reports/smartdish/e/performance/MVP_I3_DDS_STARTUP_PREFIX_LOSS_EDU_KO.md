# I3 DDS 시작 경계 prefix 누락 — 원본 JOIN

실제 job_e039f4829e4a / 8217b6921f49d550824b78909fc2bddf6b62ed17 exit2, 225.02초. 원본 terminal/result/trace/native 해시 4개 검증 및 분석기 4/4 PASS. 발행 206771, C++ received=committed 206727, 44개 누락, extra0, QoS 이벤트0, pump high-water8. 정확한 토픽별 CDR 순서 비교 결과 Clock 첫14, floor/tray 각 첫15개만 누락, 이후 모든 suffix 동일. 마지막 누락 발행은 시작+37.478ms 이하, 첫 Clock 수신+38.521ms, floor+40.500ms, tray+40.727ms. Odom/Scan 전량 일치. 정의된 압축 발행 간격0. drain timeout 이후 CONTROL_EOF는 abort 후 종료 기록이다.

HISTORY_FIRST: 기존 P4 targeted runner에는 ing.start() 뒤 250ms sleep이 존재하며 현재 MVP replay harness에는 누락되었다. 기존 P4 targeted test 14822/14823이므로 과거 조치 자체가 DDS 내부 무손실을 보장하지는 않는다. 이번 관측은 시작 경계 누락이며 middleware 상세 원인은 미확정. 250ms 안정화 한 요인만 기존 격리 replay에 재사용, 제품 QoS/Native C++/실시간 guard 변경 없음. 원본 206771개를 제거하거나 warmup으로 계산하지 않는다. 재생 전체 exact receipt 필요. 제품 실제 주행/안전 PASS 아님. 기존 I2 수동 승인 및 오프라인 parity PASS 보존.

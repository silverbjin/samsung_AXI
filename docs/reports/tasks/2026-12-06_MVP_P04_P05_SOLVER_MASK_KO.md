# P04 실제 비교 및 P05 후보

P04 실제 431, exit 0, 독립 검수 PASS, relay 47584982100 success. P02와 static/3 leg route 모두 matched. ALL_ACTIVE 62.3788→62.1339%, RETURN 52.1792→52.0882%, no observed gain. P04 not promoted. Raw physical tail HOLD, derived strict gate PASS. D06 configured depths retained, endpoint actual QoS unverified.

P05는 P02 기준 (P03/P04 OFF), Solver 호출 스레드의 Linux affinity mask 12,13→12,13,14,15로만 확대한다. 실제 431의 1초 HOME /proc/task 표본에서 같은 mask 상속 8개 보조 스레드의 합산 scheduler wait 약 1.24 CPU-seconds 관측. 단일 표본이며 인과 증명 아님. 두 물리 코어의 SMT 쌍을 사용해 내부 실행 경합 감소 가설 검수. 전역 CPU 예약/priority/Windows/WSL 변경 없음. 기존 Bullet, 1ms step, MPPI1500, 센서/STOP/DDS/QA 유지. 모든 세 구간 및 ALL_ACTIVE >=80%만 목표 PASS. 기존 원본 비교군 재사용, 불일치 arm 별도 HOLD.

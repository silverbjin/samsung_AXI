# P4-03 ECM TSV 비용 선별 — 교육용 보고서

## 가설과 실험
Gazebo Observer.cc PostUpdate에서 매 step 38열 출력, setprecision(17), 100행 flush. 실제 B1 TO_RETURN 66,934행, 44,446,320 bytes, 원본 tar/receipt/ECM 해시 재확인. 기존 output stream 연산(A)과 std::to_chars general 17자리 + 재사용 행 버퍼 + 단일 write(B), 같은 입력을 미리 parse한 뒤 ABBA. /tmp scratch, g++13.3 -O2 C++17, CPU/steady 시간에 인코딩/기록/flush/close 포함. 4개 파일 모두 cmp 및 SHA256 원본 동일. 정상 행만 비교, fault/identity semantics 및 live contention 미검증. Scratch 삭제, 원본/제품 소스 불변.

| Arm | CPU(s) | Wall(s) |
|---|---:|---:|
| A1 | .408640 | .408660 |
| B2 | .155961 | .155975 |
| B3 | .152363 | .152366 |
| A4 | .415843 | .415863 |

평균 wall .4122615→.1541705s (62.60% 감소), 절대 .258091s. B1 native sim 66.236s / real 215.011671071s, RTF .3080576959849212. +3pp 목표에 필요한 wall 절감 = T - S/(R+.03) = 19.0806191s. 오프라인 측정 절감량 전부 critical path에 반영 가정시 +.0370224pp (실측 RTF/상한 아님). 작으므로 P4-03 PARK, 신규 CI/실제 주행 생략. 성능 비율과 제품 절대 효과를 분리하는 사례.

## 다음 후보 근거
동일 실제 B1 및 유효 MPPI 300012 resource_samples 및 p3_route_safety manifest hash 검증. PID+start_ticks 일치 및 완전 관측 구간 차분. Coverage 99.25/99.41%. B1 total CPU 1949.56s, Owner runtime 251.19s, Safety Shadow child 224.29s, controller 98.34s. MPPI valid total CPU 1740.07s, Owner 226.43s, Safety Shadow 203.68s, controller75.47s. Safety child 평균 cores 1.0507/1.0558, child PID processes.json 매칭 및 session_shadow.py spawn 확인. Ruby 합계가 더 크지만 Gazebo 내부 함수/solver 비용 귀속 불가. Guard log 148744/156170 rows, 93.83/98.54 MB, 진단 경로 자체를 제품 최적화로 오인 금지. 다음 P4-04: 제품 공통 Safety Shadow callback/snapshot/writer 함수별 비용 선별, 기존 QW04 및 RTF05 재개발 금지. CPU process seconds는 wall seconds 아님. 원본 기반, 단일 요인, 모든 안전 검사/주기/물리 및 증거 계약 보존. No additional motion, no paid, no product source changes. MPPI HOLD 및 shutdown RED 불변. 실제 제품 최적화 구현/RTF 개선 미확정.

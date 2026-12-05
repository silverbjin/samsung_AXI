# I5 원본 제품 트레이 접촉 패턴 및 정지 적재 진단 전제 검토

I3 archive index의 ECM ticks/pairs와 LOAD receipt hash를 다시 확인했다. 원본 전체 ECM HOLD는 변경하지 않고 완전한 3개 구간만 재판독. 1ms step 연속성, 누락/잘림 0 검증. 원본 LOAD는 entity 158/163/168, tray_count 3, 세 식기 z 간격 약 37mm.

| 원본 구간 | 완전 rows | 최하단만 직접 접촉 | 기타 |
|---|---:|---:|---:|
| T03 정지 적재 | 1812 | 1811 | 000 1 |
| TO_RETURN | 64471 | 64471 | 0 |
| RETURN 종료 후 | 3209 | 2295 | 000 174, 010 391, 001 349 |

패턴 100은 dish_00만 tray platform과 직접 접촉. 기존 isolated 1000/0/0 또는 2000/0/0은 원본 steady TO_RETURN의 direct tray pair 관측 패턴과 동일하다. 모든 식기 direct tray contact 요구는 실제 stacked dishes의 기존 원본 관측과 맞지 않는 별도 진단 witness 조건이다. 이를 근거로 물리 gate를 낮추거나 과거 HOLD를 PASS로 소급하지 않는다. 상단 식기의 간접 지지와 실제 pose/속도/높이 및 원본 transfer contract를 별도 증거로 JOIN해야 한다. 신규 motion/제품 인수 없음.

Owner WSL2 환경 읽기 전용 확인: DISPLAY=:0, direct rendering Yes, D3D12 NVIDIA GeForce RTX3060 (SentinelX script_job_5eefc3a163cd4b7299ffc15930c39c0d). 기존 NO_GOAL admission은 공용 command/goal을 차단하며 적재 시나리오를 자동 허용하지 않는다. 신규 정지 적재 admission은 source/component 검수와 명시적인 no-motion claim, 기존 transfer/STOP/물리 증거를 요구한다. 이전 GUI full route 재실행하지 않음.

Level5 실제 recovery 47486105600은 join commit 후 exit75, 47486189238에서 DUPLICATE_NOOP 및 자동 GUI admission 준비 완료. 제품 source 26900a5의 기존 증거를 변경하지 않았다. 다음은 실제 GUI full-server residual 진단 구현 및 독립 admission, 제품 안전 계약 유지.

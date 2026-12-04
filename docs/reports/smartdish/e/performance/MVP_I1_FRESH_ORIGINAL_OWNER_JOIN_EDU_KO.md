# I1 실제 검수 JOIN

- PIN 97ac57c9f784a62d06def0f9179bcf8894f337b9, Run 20261204T062500Z-306004, SentinelX job_58de1ec736ac, 종료 1 / 610.63s.
- 원본 149/149 SHA256 및 sidecar 일치, 140142838 bytes, 9d7cfa21ba05f09efc1e5a7ad62aea66168d17ef456a7a446d89faa318b81a5f.
- 세 구간 Nav2 SUCCEEDED, 동일 식기 LOAD/UNLOAD, 독립 STOP replay PASS (1.342/1.345/1.304s). Odom guard 최대 159.75ms. 원본 수신/소비 경계 유지, 직접 속도 명령 0.
- Native RTF 48.03 / 28.93 / 47.17 / 38.70%; 기존 RTF80 gate 재실행 결과 TARGET_NOT_MET. Native와 Steady 일치.
- 기존 Pose 장애 재현 없음; 실제 reselection 0회이므로 수정의 인과적 효과는 미확정. CI의 정확한 first-fault fixture와 실제 전 구간 성공을 구분.
- Gazebo server 종료 segfault RED; RViz 0, 잔여 프로세스 0. Strict B NOT_RUN, owner HOLD, 제품 인수 false.

다음: 동일 PIN I1-E A/B 비교를 위한 준비 브랜치 소스 포팅, 실제 원본 adapter 검증, CI 및 exact release. I1을 단순 반복하지 않음. 종료 RED는 G07까지 보존하며 실주행 성능 진단의 독립 판정을 유지.

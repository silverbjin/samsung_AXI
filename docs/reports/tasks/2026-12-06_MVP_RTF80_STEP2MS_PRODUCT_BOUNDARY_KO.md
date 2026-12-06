# RTF80 — 2ms 제품 실제 통합 및 최초 이동 안전 장애 분석

## 성과
2ms opt-in product admission, 기존 1ms 유지, P02 affinity [12,13], D06 Odom history64/32, MPPI1500, Native Safety depth16, 기존 모든 motion safety 유지. 신규 Component CI 47654743713 성공, ZIP 및 result receipt SHA 대조. Owner IMU component 6000 steps, IMU 200Hz/4ms 및 6ms 각800, Clock500Hz/2ms 4000. 이전 테스트 XML 직렬화 비교 오류는 테스트 수정만으로 해소, 재실행 통과. 신규 5개, 기존 route 10개, Level5 receiver 6개 테스트 PASS. 기존 P02 성적 덮어쓰지 않음.

## 실제 2ms 제품
Release b67d5fe3726b37566d1a4faf6f637b686a412f0e, Run 20261206T132702Z-434, SentinelX job_ea38ba678a0e, 123.23s, exit1. World 0.002s 및 Bullet hash 일치. startup_admitted 137.881755109s, listed safety checks PASS, TO_TABLE goal accepted 140.738175104s. 기존 P05 432/433 pre-goal Clock DDS RED와 달리 이 실행은 실제 기동·Goal admission까지 도달. Native ingress 6660=6660=6660, QoS event0; STOP Odom 1784=1629+155 pending, loss/overflow0; recorder 8812=8812, drop0. 단일 run 범위, 전체 DDS 원인 해결/제품 인수 아님.

## 최초 실패
140.985327866s E_MOVING_SENSOR_OR_GRAPH. graph_ok true, scan age0.291398s <0.8s, Odom age0.300474945s >0.3s. Goal canceled 141.006677835s, STOP verified 142.344789325s; direct velocity0, 완료 leg0. 2ms 전체 주행 RTF 미측정. 안전 조건 완화하지 않음.

| 경계 | 마지막 장애 전 timestamp | 최초 장애 후 timestamp | wall gap |
|---|---:|---:|---:|
| 독립 Recorder Clock | 29.608s | 29.610s | 339.084ms |
| 독립 Recorder Odom | 29.600s | 29.620s | 346.635ms |
| 독립 Recorder Scan | 29.600s | 29.700s | 374.512ms |
| STOP Odom original callback | 29.600s | 29.620s | 345.323ms |

독립 Gazebo Native Stats는 ROS gap 내부 140.725447448~140.928775382 steady 사이 sim29.644→29.848s 진행. 따라서 전역 시뮬레이션 정지나 Owner 소비 경계만의 지연으로 설명할 수 없음. ROS 수신 공통 지연과 이후 burst 관측. Bridge worker 2초 구간 CPU ~33~37%는 인과 증거 아님. 직접 GZ source emission, bridge callback, ROS publish, DDS take 경계 미계측; Bridge 원인 확정 금지. 안전 게이트 유지. 원본 archive 및 선택 raw SHA 검증 완료.

## 결정
2ms의 기존 격리 + GUI 실제 CPU 절감 증거 및 이번 startup 통과 성과 보존. 동일 후보의 무근거 full-route 재시도와 DDS 전역 설정 반복 금지. 다음은 공통 ROS delivery 지연 경계의 제한된 분석 및 근거 있는 단일 bridge 개선 후보. 기존 topic 이름/형식/direction/QoS/authority, STOP Freshness .3s, Scan .8s, 정확한 물리 Step 및 전체 route RTF80 조건 유지. RTF80 미측정, 전체 DDS·물리 및 사용자 인수 HOLD.

Level5 producer job_48135a387cfb, relay 47655533117 SUCCESS, 수동 재전달 없이 종료 및 Claim closure. P02 reference unchanged.

Evidence: docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_step2ms_first_product_boundary_20261206.json, docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_step2ms_imu_receipt_20261206.json.

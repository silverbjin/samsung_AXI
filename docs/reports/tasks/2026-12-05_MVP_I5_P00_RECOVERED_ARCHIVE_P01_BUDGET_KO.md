# I5 P00 원본 복구 검수 및 P01 비용 예산

- 실행: 20261205T140839Z-426 / job_6c598fd7bd9b / GUI Owner / AI OFF
- 기존 독립 검수 HOLD 유지. 수정된 별도 읽기 전용 검수기는 Graph UNKNOWN/0을 실제 history depth 증거로 간주하지 않는다. 요청 32 확인, 실제 history 미확인. rclpy Subscription 공개 QoS 조회 API 미노출. 기존 strict 검수 코드와 원본 아카이브 변경 없음.
- RTF: TO_TABLE 63.6877%, TO_RETURN 46.6343%, TO_HOME 63.0764%, ALL_ACTIVE 55.9980%, 세 주행 합산 55.9683%. 목표 미달.
- Goal 3/3, STOP replay 3/3, STOP DDS reported lost 0, overflow 0; 수신 11077, 소비 10919, 종료 pending 158. Guard 최대 age 101.02ms, 전체 소비 최대 delay 2.7637s. Native 465256/465256, qos event 0. 교차 Odom 8499건 일치. 발행 분모 미측정, 원인 미입증. D05는 단일 성공 관측이며 제품 승격 불가.
- 물리 파생 검수 적재 63276/63276 support, 최대 중심 이동 2.9685mm. 원본 마지막 행 HOLD, 파생에서 1행 제거. Gazebo shutdown RED는 진단 정책으로만 분리. 정식 인수 HOLD.
- P01: 실제 CPU pressure 21~25%, I/O pressure 0.03% 미만. 적재 2.1443ms/1ms -> 1.25ms까지 41.71% 단축 필요. 전체 1.7858ms -> 1.25ms까지 30.00% 단축 필요. 프로세스 CPU 집계는 인과 증거 아님. Gazebo/Owner/bridge 비용 및 Contact/clock QA 발행 경계 검토, 제품 안전 증거와 실시간 소비 계약 유지. 새로운 런타임 변경은 단일 변수 component/실제 검수 후 승인. UI, MPPI1500, Native ingress, 기존 안전 문턱 유지. 다음 단계는 안전한 비용 감소 후보 준비; 실제 실행 자동 승인 아님.

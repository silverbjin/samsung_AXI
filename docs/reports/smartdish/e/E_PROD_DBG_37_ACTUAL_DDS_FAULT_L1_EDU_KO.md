# DBG-37 — 실제 Jazzy DDS 장애 주입 L1 개발
## 선행 게이트 검수
기능 PIN 757e69d739f9ae49ff03def54628066952d930ec, actual Run 46316234756 최종 success (3/3 real sessions, 3/3 independent QA, aggregate E_SAME_SHA_THREE_COLD_RUNS_PASS). Common image ID sha256:a634ca21ec24eff6cf90eb02ba0ad1f9aad148723f250aa602768390b17edb76. A/C regression first attempt apt package download HTTPS connection fail (exit100, code tests NOT_RUN). 정확히 실패한 jobs만 동일 SHA로 1회 재실행: A Run46316240158 attempt2 success, C Run46316240038 attempt2 success. 제품 코드 수정이나 기존 성공 세션 재실행 없이 13/13 workflow 최종 success. 이전 실패 이력 보존.
|Slot|Session artifact|TAR SHA256|exact index|post-plan dwell s|QA artifact|
|---|---:|---|---:|---:|---:|
|1|15331764315|f93b769569498e9fcf9d447e8edbf13c109c9248b4b7416ea75a4051aa732a8e|113/113|1.003132608|15332402321|
|2|15332367077|3ce53a99970f9739c7d6069b9a23c59d5f5b7f4e388c9ba8b8bb3b7565f37200|113/113|1.015887106|15331509797|
|3|15332766149|40b8a286ed971c11495e75619134360ce1e28d51f5d10b310c9be80ce7d590a5|113/113|1.014674732|15332327580|
실제 3 TAR sidecar 및 exact internal set/hash 총 339/339 확인. 각 3legs succeeded, nested PID888 SIGINT 1회, all_writers_exited=true, supervisor exit0/clean/remaining[]. QA JSON source/slot/verdict 및 post-plan dwell/exit 일치. 개별 nested exit status 자체는 아직 미확보. 이전 CM/TSV 장애가 신규 실제 세 실행에서 재발하지 않았으나 근본적인 모든 타이밍 부하에 대한 입증은 아님.
## 구현
별도 workflow `smartdish-e-product-dds-fault-l1.yml`, test-only script `smartdish_e_product_dds_fault_l1.py`. pinned official Jazzy container, 실제 colcon A build 및 설치 모듈 byte match, 각 case 별 domain 201~213/LOCALHOST isolation. 실제 별도 프로세스 rclpy publisher와 PhysicalOperations.attach 실제 subscriber/StopMonitor/capture_final_stop 재사용, 실제 monotonic time 사용. 제품 source 경로에 fault injection 추가 없음. no NavigateToPose client, no velocity publishers; graph checked during spinning. Test fixture Odometry는 실제 Gazebo 물리 증거가 아니며 actual DDS 경로 검수만 수행.
|Case|의도|기대|
|---|---|---|
|normal|100ms publish|실제 fresh dwell PASS|
|gap_recovery|550ms 발행 공백 후 복구|PASS + 측정 gap>.3|
|executor_200ms|200ms executor 중지|PASS + 발행 지속|
|executor_550ms|550ms pre-gate executor 중지|stale baseline 관측 + PASS|
|executor_mid_gap|gate 중 450ms 처리 공백|PASS + 실제 gap>.3|
|publisher_stop|Odom 지속 중단|정지 증거 불승인|
|persistent_gaps|450ms 발행 간격|불승인|
|duplicate|동일 header 반복|불승인|
|reverse_header|header 시간 역행|invalid epoch 불승인|
|nonfinite|NaN twist|guard fault 불승인|
|moving|.02m/s fixture twist|정지 불승인|
|short_dwell|.75s 발행 후 중단|불승인|
|cpu_io|측정 가능한 CPU + fsync I/O 동시 부하|실제 fresh proof PASS|
raw receive/publish timestamps, gate receipt, independent positive raw arithmetic, actual injection proof, child exit, installed bytes 및 source/run identity, exact evidence SHA index. 모든 negative case도 기대 안전 차단 및 장애 실측 증거 필수. 시나리오별 35s watchdog, 3s 게이트 유지. Actual DDS packet-level network latency shaping 및 Gazebo /clock epoch discontinuity/물리 스트레스는 이 구현 범위가 아니다. 다음 DBG38 실제 Gazebo 부하에서 검수. 신규 CI는 커밋 시점 미확정이며 결과를 반드시 확인 후 다음 단계.
## 상태
DBG36R2 actual/retry regressions PASS. DBG37 IMPLEMENTED / CI_PENDING. WSL2_RELEASE_HOLD, private model 및 main merge 금지.

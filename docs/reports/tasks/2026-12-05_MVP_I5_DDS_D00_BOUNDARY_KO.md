# I5 DDS 실제 적재 CDR 종료 JOIN 및 D00 원본 장애 경계 분석
2026-12-05 KST. 범위: 기존 원본 읽기 전용 진단, 제품 인수 아님.

## 종료 증거
- Claim I5_DDS_ACTUAL_LOAD_f791178, source f79117807f8bc27dd4de783d5060fcb312a84cbc, job job_ee176b93766a, exit 0, duration 59.55s.
- 기존 독립 검수 script_job_1efe8dd856d74fb7b94322365b532fdc 알림은 not_found(동기 실행 결과 또는 만료); 신규 읽기 전용 원본 재검증으로 receipt SHA256 44732cdcba1f87ec147e41cd8a664a61701d51a6ef01e7e59f385c824f8faf92 및 arm별 원본 64개 총 128개 hash 일치 확인.
- docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_dds_actual_load_receipt.json
- 양 arm 32/32 ready, 13003 원본 CDR exact, STOP Odom 212 exact, loss 0. SHM 신규 256/0, UDP socket 192/128, UDP 후보 all_bound_loopback true. 원본 workload 12s, 기록된 /clock 4250, 두 contact 4250/4248, /odom 212, /scan 43.
- FastDDS 2.14.7, rmw_fastrtps_cpp 8.4.5 실제 설치 확인. 격리 CDR 재생은 종료, SHM 인과 미확정.

## D00 실제 실패 원본
A: run 20261205T083337Z-306029, archive SHA256 a729ddb3c314c4789dccdd8058938faa1c34f02826e495953c77c182d89c0952.
- INIT_COMPLETE 536.457698804s, native DDS_EVENT /clock steady 539673469071ns, callback_count 445, total_change 31, received=committed=911. first fault ARCH_STARTUP_DATA_CHILD 540293334986ns, 619.866ms 후. goals=0.
- Native log SHM port7003 open_and_lock_file failed. 로그 발생과 loss 인과 미확정.
- safety startup_data at 539.730111163s: ODOM_FRESHNESS FAIL, odom_at 539.332072231s (age 398.039ms), CLOCK_EPOCH/SCAN_FRESHNESS PASS. STOP Odom received 1483, lost 0, pending 153, max_depth 153/256, max consume delay 1.287s. 해당 수신기의 무유실은 /clock 무유실을 뜻하지 않는다.
B: run 20261205T090524Z-306031, archive SHA256 99ce09276d338b6136e0f8cb6afa1495f426edc85c3467f82dabcaf37fe660d1.
- INIT_COMPLETE 365.550108136s, first fault PHYS_CALLBACK:MVP_STOP_ODOM_DDS_LOSS 371145641899ns, goals=0. STOP received 1758, lost 4, max_depth 49/256, max consume delay 1.452485633s, drained 1397, pending 0. 361 차이는 종료/처리 경계 추가 확인 필요, 앱 overflow 또는 DDS loss로 단정 금지.
- Native recorder COMPLETE received=committed=6323, qos_events=0. Safety startup_data 최종 snapshot 376.317562675s all PASS는 first fault 이후 값이므로 fault 당시 PASS 증거가 아니다.
- raw_stop/odom_full.jsonl은 A 213, B 238행이며 전체 ingress 수신과 범위가 다르다. 앱 seq는 RTPS writer sequence 아님.
- 실제 publisher 발행 원본, RTPS writer sequence, loss callback 정확한 시각(B), matched GID 이력, DDS thread별 schedstat은 현재 확인한 원본에서 충분히 입증되지 않음. 기존 i5_server_probe는 서버 스레드 계측으로 DDS executor의 증거가 아니다.

## AS-IS / TO-BE
Publisher -> bridge -> DDS Writer/Reader -> take/executor -> callback -> queue -> Owner Runtime -> STOP Guard.
DDS loss event는 RMW 보고이며 wire drop, reader history 교체, callback starvation 원인을 구분해야 한다. Native received=committed는 해당 callback 이후 보존만 입증. 소비 지연은 원인 후보이지 DDS event 인과 증거가 아니다.
TO-BE: 실제 endpoint GID/QoS/매칭 이력, 수신 monotonic 및 지원되는 sequence, DDS loss 시각, scheduler wait와 queue를 최소 계측하여 같은 clock 축으로 JOIN. 기존 fail-closed 유지.

## 가설 우선순위 및 결정
H4/H6/H3 우선: 1.287/1.452s 소비 지연 및 작은 queue 점유에도 유실, 수신기별 차이. 단순 앱 queue 포화는 지지되지 않음. H2/H7 중상: 두 장애 모두 초기화 후 goal 이전; 진단 구독 부담과 discovery 경쟁 확인. H1 중간: SHM 경고 A에서 관측, B Native 무유실, replay 양 arm 통과하므로 SHM 단독 원인 미확정. H5/H8 보류: 실제 발행 및 GID 원본 부족.
D01 실제 제품 초기화 최소 계측 우선. 기존 default DDS 및 QoS 보존, 이후 근거에 따라 ready barrier, UDP 진단 프로파일, 수신 구조 중 최소 한 가지 변경. 전체 replay 반복 금지. UDP는 기존 XML 재사용하되 SYSTEM_DEFAULT 전환 전 통신 격리 동등성 검증 필수. Bullet 전체 주행과 물리 인수 HOLD. ROOT_CAUSE_CONFIRMED/MITIGATION_VALIDATED 모두 미충족.

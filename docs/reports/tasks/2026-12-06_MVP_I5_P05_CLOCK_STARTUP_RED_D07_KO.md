# P05 실제 Owner 기동 RED 및 D07 수신 경계 분석

## 결론
P05 기존 성공 CI 원본 JOIN 및 실제 컴파일된 affinity helper 검수는 유효하다. 전체 실제 주행 432는 pre-goal DDS RED로 종료되었으므로 성능 비교 불가. 기존 P02를 범위 한정 진단 기준으로 보존한다. D04 엄격 HOLD, 근본 원인 UNPROVEN, 기존 활성 주행 범위 개선 증거 및 D06 STOP Odom 64/32 유지.

## 실제 원본 검증
- Job job_1686bc2c8a1e, run 20261206T065100Z-432, exit 1, 115.85초. Goal/direct velocity 0/0, SAFE_HOLD 기록. Localization/Nav2 startup ACK, Native Ingress /clock DDS_MESSAGE_LOST 37, callback_count 601, received=committed=1237. 최초 오류 ARCH_STARTUP_DATA_CHILD. INIT_COMPLETE 후 2.614초에 유실 이벤트, 그 후 969.774ms에 first fault.
- 기존 20261205T083337Z-306029 /clock loss 31, accepted=committed=911과 동일 pre-goal 경계 재발. 당시 SHM warning은 이번 원본에서 확인되지 않았으며 인과 미확정.
- 원본 archive SHA256 bd246d2621b6f95491ef292fb20e5a9663213dd7a83b0d56a0857f86916228a7 대조. 독립 native raw recorder spool 7106/7106, drop 0, 원본 CDR SHA256 각 행 및 전체 spool hash 확인. /clock 3281건, fault ±1초 1517건. fault 전후 independent clock 22.708s→22.709s (수신 간격 2.449ms). Native safety clock 마지막 22.475s로 independent fault 직전보다 233ms 뒤처졌다. 독립 수신기에서 해당 순간 전체 clock 전송 정지의 증거는 없으며 특정 reader 경계 의심. Publisher 전체 분모/RTPS 누락 위치는 여전히 미확정.
- STOP Odom 1350 수신=1200 소비+150 pending, DDS loss/overflow 0, FIFO max 150/256, 최대 소비 지연 1.4866s. 이 수신 경계는 현재 first fault가 아니다. Native safety odom freshness FAIL은 유지.
- D01 graph 실제 /clock ros_gz_bridge RELIABLE offered, depth=0/UNKNOWN은 유효 깊이 미확인. Native C++ 소스는 BEST_EFFORT KEEP_LAST16 공통 QoS. endpoint pairwise match, per-reader scheduling, writer/reader history/RTPS sequence 원인은 미확정. 새로운 원인 확정이나 QoS 안전 게이트 완화 금지.

## Level 5 종료 복구
실제 inotify terminal producer 성공, product proof 8ba7e6c31e722e423cdbcaf80eeade523826f4ad. Relay 47620331268은 I5_FULL_ACTIVE로 실패: 이번 dispatch 등록에서 direct job status를 ACTUAL_DIAGNOSTIC_DISPATCHED로 기록한 오류. 정확한 기존 receipt/job/source/claim 확인 후 status만 WAIT_TERMINAL_JOIN으로 보정(969cf4b), 같은 terminal만 replay 47620611854 SUCCESS, controller 37b9011에 closed=true 및 journal 기록. 원래 P05 CI/실행 재시작 없음. 향후 dispatcher direct job에는 WAIT_TERMINAL_JOIN을 사용. 새 실행/repair 권한 없음.

## D07 다음 개발
1. 기존 native receiver의 /clock만 RELIABLE reader 후보로 검토한다. 실제 writer RELIABLE offered 및 endpoint 호환성, reader history, 메시지 유실 callback, callback→commit 일치, clock freshness/epoch fail-closed 보존을 독립 component에서 검수한다. 기존 STOP Odom/scan/contact 및 physics/affinity 변경 금지.
2. 실제 startup no-goal 범위에서 원본 pre-goal failure boundary와 같은 조건 검수. 가능하면 paired reader 증거, per-topic callback/GID/sequence 지원 여부와 scheduler wait 확인. 전체 주행 반복보다 먼저 시작 경계만 검증. 기존 transport replay 두 arm 결과 재사용; UDP/SHM 전역 변경 금지.
3. 후보 통과 후에만 새 immutable admission을 거쳐 P05 전체 주행 및 P02 비교. 실패 시 원본 유지하고 가설 재평가. RTF80/제품/Owner 인수 미달, 제품 수락/자동 dispatch 권한 없음. 기존 P05 성공 CI 및 Owner helper 검수 반복 금지.

[원본 추가 분석 증거](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_p05_clock_startup_red_20261206.json)

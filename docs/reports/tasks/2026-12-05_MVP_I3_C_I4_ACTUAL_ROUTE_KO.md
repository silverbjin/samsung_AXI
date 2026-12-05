# I3-C/I4 실제 WSL2 전체 경로와 종료 검수

- 제품 PIN `5bdaa70b2b133dc02ea644912f817b33e6c02169`, Run `20261205T004811Z-306026`, SentinelX `job_4ea230b23e61`. 기존 [컴포넌트 CI](https://github.com/silverbjin/samsung_AXI/actions/runs/47446884176)와 정지 검수 결과를 재사용했습니다. 실행 명령은 `python3 scripts/smartdish_mvp_sentinelx_ecm.py PIN RUN`입니다. Owner Windows WSL2 Ubuntu 24.04 GUI, AI OFF, Native Ingress Depth 16, MPPI 1500 및 상세 ECM으로 1회 수행했습니다.
- 전체 경로 주행 3/3과 STOP 원본 검수 PASS. STOP 유지 시간은 1.301/1.565/1.304초입니다. 동적 식기 ID 158/163/168의 LOAD·UNLOAD ACK가 일치합니다. Native Ingress 수신·커밋·소비가 각각 464,413건으로 일치했고 QoS 이벤트 0건입니다. 발행 전체 건수는 미계측입니다.
- 종료 후 독립 검수기가 자동 실행되어 exit 0으로 완료됐습니다. 보관된 원본의 171개 내부 파일 및 SHA256을 재검증했습니다. [Level 5 실행](https://github.com/silverbjin/samsung_AXI/actions/runs/47458299439)이 제품·자동화 원장에 종료 증거를 반영해 Claim을 닫았습니다. Gazebo 자체 종료 오류는 원본에 남겼으며, 다른 프로세스의 잔류와 강제 종료가 없음을 확인했습니다.

| 구간 | Native RTF | Native Wall(s) | Gazebo Server 주 스레드 CPU(µs/step) |
|---|---:|---:|---:|
| TO_TABLE | 60.42% | 71.80 | 1,001 |
| TO_RETURN | 35.28% | 182.75 | 2,168 |
| TO_HOME | 58.50% | 107.05 | 1,068 |
| ALL_ACTIVE | 47.53% | 392.72 | 1,464 |

적재 수거가 전체 활성 Wall의 46.53%, Sim의 34.54%를 차지했습니다. 주 스레드 CPU/step은 약 2배인 관계를 보였습니다. 상세 ECM을 켠 I2의 전체 47.45%, 적재 35.05%와 차이는 각각 +0.07%p/+0.23%p입니다. 서로 다른 실행이어서 Native Ingress의 인과 효과로 귀속하지 않습니다. I5 첫 분석 대상은 적재 구간 Gazebo 서버의 물리·센서 업데이트와 Owner·Bridge 처리량입니다. 주행을 반복하기 전에 기존 원본으로 비용의 시간 정합을 점검합니다.

원본 ECM은 잘린 행이 있어 물리 검수 HOLD입니다. 마지막 주행 종료보다 4.821 Sim-s 뒤인 행 하나를 제외할 수 있음을 기존 검수기로 확인했고, 검수용 사본에서 주행 3구간의 엄격 스텝 재생과 독립 B 재생이 모두 PASS였습니다. 적재 구간 지지 증거는 65,317/65,317입니다. 원본·파생 검수·공식 인수 판정을 따로 기록했습니다. RTF 80% 미달 및 공식 인수 HOLD입니다. [문제 해결 보고서](../issues/2026-12-05_MVP_I3_C_I4_ECM_TAIL_KO.md)

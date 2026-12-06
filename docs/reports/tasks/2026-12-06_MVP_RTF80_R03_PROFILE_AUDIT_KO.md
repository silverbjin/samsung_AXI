# MVP RTF80 R03 제품·검수 프로파일 감사

P05 재시도는 주행 목표 전 `/clock` 유실 23건으로 종료됐고 앞선 시도에서도 37건을 기록했습니다. R03에서는 기존 P02 `20261205T231351Z-429`의 WSL2 GUI 원본을 SentinelX에서 읽었습니다. 실행 PIN의 기존 `smartdish_mvp_i5_archive_review.select_files`와 `review`로 외부 tar SHA256, 선택 파일 11개와 내부 SHA256 인덱스를 대조하고 Nav2 UUID별 Native Stats 창을 다시 계산했습니다. 아래 샘플은 약 100ms Native Stats 간격의 평균이며, CPU는 관측 시점의 서버 메인 스레드 누적 시간 차이입니다.

| 구간 | Native RTF | 실제 ms/step | 서버 메인 CPU ms/step | Native Stats 창 중앙값 / p95 ms/step |
|---|---:|---:|---:|---:|
| TO_TABLE | 70.14% | 1.426 | 0.898 | 1.416 / 1.653 |
| TO_RETURN | 52.18% | 1.916 | 1.324 | 1.888 / 2.325 |
| TO_HOME | 71.90% | 1.391 | 0.870 | 1.379 / 1.640 |
| ALL_ACTIVE | 62.38% | — | — | — |

1ms 시뮬레이션 스텝에서 80%에 필요한 실제 시간은 1.25ms/step입니다. 적재 복귀의 Native Stats 창 1,209개 중 이 예산 안에 든 창은 0개입니다. 평균 실제 스텝 시간을 약 34.8% 줄여야 합니다. 같은 실행에서 서버 메인 스레드의 적재 복귀 CPU 관측분은 84.37초(120.17초 표본 범위)입니다. 이 결과는 스파이크 몇 개를 제거하는 접근의 한계를 보여줍니다. P02의 세부 Physics/Solver 함수 시간은 미계측입니다. P01 대비 TO_HOME 길이 차이 5.618%로 전 구간의 정식 비교는 HOLD입니다.

| 관측 경계 | 확인 및 결정 |
|---|---|
| 원본 DDS | Native Recorder 478,132건 수신·기록 일치, 누락 0. Recorder가 RAW 시작 승인과 독립 재생에 필요합니다. 548.91MB spool의 분할과 132.42MB canonical gzip 변환은 제품 supervisor 종료 후 처리합니다. |
| 안전 및 주행 | Native Ingress 449,437/449,437, QoS 이벤트 0. 기존 STOP replay 3/3과 lifecycle ACK 3/3. Pose·Contact 관측은 동작 중 신선도·위험 검사와 연결됩니다. |
| 상세 ECM | `MVP_LIGHT_INTEGRATED` 이름으로 실행됐지만 I3 route admission 때문에 상세 ECM이 켜져 있습니다. 83.31MB step trace를 기존 독립 물리 검수가 사용합니다. 기존 WSL2 ECM A/B와 Compact QA CI의 성능 근거를 재사용해 이 토글의 반복은 보류합니다. |
| 상세 로그 | pose 결정 16.78MB 중 대기 행 9.77MB, Contact 상세 12.98MB. 앞선 Compact QA는 원본 크기를 줄였지만 경로 일치 CI에서 적재 RTF 개선을 관찰하지 못했습니다. |
| 서버 probe | P00 계열에서 상세 CPU trace가 이미 꺼져 있습니다. 남은 probe는 Bullet 실효 확인과 P02 스레드 affinity 설정도 수행합니다. |

R03 원본 감사 및 R04 성능 예산 확인 PASS. R04에서는 같은 계약에서 적재 서버 시간에 영향이 있는 단일 후보를 준비합니다. 후보의 기존 물리·시간 근거와 겹침을 먼저 검토하며, 1ms step, 세 동적 식기, STOP·CM·DDS, MPPI1500 및 카메라 정책을 검증 조건으로 사용합니다. 새 CI·Gazebo 주행 NOT_RUN. P05 HOLD, strict D04 HOLD, Owner 인수 및 RTF80 HOLD.

[정량 원본 검수](../smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_r03_profile_audit_20261206.json) · [P02 비교](2026-12-06_MVP_P02_AFFINITY_COMPARISON_KO.md) · [R01/R02 종료](2026-12-06_MVP_RTF80_R01_R02_TERMINAL_REVIEW_KO.md)

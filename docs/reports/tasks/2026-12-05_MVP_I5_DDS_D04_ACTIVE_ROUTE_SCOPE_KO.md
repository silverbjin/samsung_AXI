# SmartDish E I5 DDS D04 — 활성 주행 범위 개선 검증 및 엄격 판정 보존

## 결론
- STOP Odom RELIABLE / KEEP_LAST depth 5, Application FIFO 256, LOCALHOST 기본 transport. Native Ingress와 기존 STOP/freshness 계약 변경 없음.
- 두 독립 실제 Owner WSL2 GUI Bullet 전체 주행에서 각 Goal 3/3 및 STOP 3/3, DDS 교차 검수 각 9/9. DDS 수신 문제 개선 검증 범위만 MITIGATION_VALIDATED_ACTIVE_ROUTE_ONLY. DDS 추가 변경 동결. 근본 원인 UNPROVEN, Publisher 전체 발행 분모 NOT_MEASURED.
- 기존 엄격 D04 판정 HOLD와 두 번째 실행 exit 1은 그대로 보존. 제품·Owner·정식 물리 검수는 HOLD. 안전/Runtime gate 변경 없음. 

## 실제 결과
| 지표 | D02 20261205T104208Z-422 | D03 20261205T105924Z-423 |
|---|---:|---:|
| STOP Odom 수신 | 10862 | 10702 |
| DDS loss | 0 | 0 |
| FIFO overflow / fault discard | 0 / 0 | 0 / 0 |
| Native ingress 수신/기록 | 459416/459416 | 452020/452020 |
| Native raw recorder 수신/기록 | 491107/491107 | 483696/483696 |
| 실제 Goal 성공 | 3/3 | 3/3 |
| Odom 교차 일치 | 8428 | 8266 |
| 최대 Guard age | 109.19 ms | 91.63 ms |
| 적재 support sample | 636/636 | 626/626 |
| 원본 exit code | 0 | 1 |

## 종료 오류의 정확한 범위
D03 E_TRANSPORT_DIAGNOSTICS_INCOMPLETE: passive Gazebo pose TSV 8384번째 마지막 행 12열 중 11열, 마지막 newline 없음. 최종 TO_HOME STOP 검증 이후 6.415138617초. 아카이브·SHA256SUMS·원본 파일 해시 대조. 원본을 수정하지 않고 임시 분석본의 최종 불완전 행만 제외하여 기존 transport_summary 및 review_pose_path 실행. 오류 0, 채택된 robot/dish pose 7185건 exact, tap_only/dds_only/dds_not_adopted 0, 채택 간격 최대 50ms. lifecycle ACK 3, world paused, clock quiescent, cleanup exit 0/forced false. 이것은 주행 DDS 유실과 구분된 passive log 무결성 문제이며 정확한 writer 종료 원인은 추가 확인 대상이다.

## 다음 개발
I5_BULLET_FULL_OWNER_COMPARISON_REVIEW. ODE/Bullet 비교에는 STOP QoS 변경 교란을 명시한다. Passive pose writer 종료/기록 무결성은 별도 제품 blocker로 유지하고 정식 인수 전에 해결한다. DDS runtime 수정이나 동일 목적 주행 반복은 신규 DDS 장애 증거가 없는 한 하지 않는다. Main 병합/AI ON/Owner 인수 권한 없음.

## 증거
- D02 원본 검수: i5_full_owner_20261205T104208Z-422.json
- D03 원본 검수: i5_full_owner_20261205T105924Z-423.json
- 범위 한정 재검수 receipt: docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_dds_d04_active_route_scope_20261205.json
- receipt SHA256: 9919969e86c943225d30d51c00b29b1273270c5905ddf65187b0710b35ae08fd
- SentinelX 독립 read-only review: script_job_bc6217dd209941c69d9301104803302e

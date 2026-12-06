# SmartDish — 실제 Owner WSL2 GUI AI OFF RTF80 측정 달성

## 결론
Run 20261206T135352Z-435, Release 0b4ebe7e5f004380cf58ca834a1fa893ca0fcf55, SentinelX job_d1cc2463cf8c, exit 0. 실제 제품 진단 세 구간과 ALL_ACTIVE Native RTF 모두 80% 이상. 독립 검수 PASS_P01_CONTACT_NATIVE_DIAGNOSTIC_JOIN, 원본 182개 SHA 대조, Level5 종료 CI 47658446883 성공. 제품 기본 승격/사용자 인수 아님.

| 구간 | 기존 P02 | 신규 2ms+Contact 분리 | 관측 차이 | 경로 일치 |
|---|---:|---:|---:|---|
| TO_TABLE | 70.14% | 94.96% | +24.82%p | PASS |
| TO_RETURN | 52.18% | 86.46% | +34.28%p | PASS |
| TO_HOME | 71.90% | 95.26% | +23.36%p | HOLD |
| ALL_ACTIVE | 62.38% | 90.80% | +28.42%p | HOME 불일치 |

## 물리·안전
- 세 Goal SUCCEEDED, LOAD/UNLOAD ACK, 같은 동적 식기 3개 및 종료 tray0, STOP 원본 dwell 3구간 PASS, 직접 velocity0, first_error null.
- 2ms active rows: TO_TABLE23218, TO_RETURN35733, TO_HOME26962. 전 구간 ground support 및 적재 구간 tray support 모든 step PASS, 예상 외 접촉 없음. 최대 적재 중심 편차 2.962mm, Z 오차 0.202mm, tilt0.001530rad. 원본 post-route 마지막 1행 malformed; 기존 derivative reviewer의 독립 PASS 보존, formal original physics HOLD. Gazebo 종료 segfault는 기존 사용자 정책상 진단 전용, 다른 종료 계약 통과.
- Native Safety Ingress 252401=252401=252401, QoS event0. STOP Odom 11517=11366+151, reported_lost0 overflow0. 독립 cross receiver 2236+3493+2608=8337 동일. 최대 guard age64.894ms <300ms, max consume delay2.143s(전체 범위). DDS 1 run scope PASS, publisher denominator 미계측 및 effective QoS history 미확정, root cause 미확정, strict D04 HOLD 보존.

## 비교 해석
1ms P02 대비 static 8개 비교 일치(Physics Step/경로 문자열 정규화), 분리 Bridge는 의도한 추가 요인. TO_TABLE max path65.52mm, length1.217%; TO_RETURN max151.30mm, length1.759%; 기존 경로 일치 PASS. TO_HOME 종료 차이120.864mm >100mm로 HOLD. 세 구간 절대 RTF80 달성은 경로 비교와 별도. 2ms 및 Bridge 분리가 결합된 결과, 단독 인과 효과 아님. 정지 Bridge A/B에서 gap 미재현, RTF 차이 +0.031%p.

## 다음 결정
추가 RTF 최적화 동결. 성공한 run435/Pin 원본 재사용 및 정식 AI OFF 인수 준비 집중. 기존 1ms 기본값 유지. formal physical·DDS strict root-cause HOLD 및 AI ON 미검증 보존. 성능만 재확인하기 위한 반복 실행 금지, 남은 필수 증거가 있을 때만 범위 한정 검수.

[Terminal proof](docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_full_owner_20261206T135352Z-435.json), [Comparison](docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_step2ms_bridge_p02_comparison_20261206.json), [Achievement](docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_step2ms_bridge_achievement_20261206.json).

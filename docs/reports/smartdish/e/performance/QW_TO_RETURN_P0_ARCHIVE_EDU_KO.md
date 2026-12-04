# TO_RETURN P0 — 원본 기반 전이 및 물리 접촉 분석

## 실행 증거
- 분석기 PIN 9fe9d21f9c4940fea949b060df15e2fea5a4694b; 원본 runtime PIN 25ec874b54dd4428dcdc1ea6061be38146a01e3b
- 4개 tar SHA256 재검증, 원본 직접 스트리밍 분석(추출본 미사용), 44 windows, 단위 테스트 4/4 PASS.
- full result SHA256 392130a7ffcb82272d95c65e18cef02bed8b4bc05be312d27c4eada6efc49dad, 원격 경로 ~/.local/state/smartdish-rtf-stage-evidence/qw08-contrast-20261202T145929Z/p0-9fe9d21f9c4940fea949b060df15e2fea5a4694b.json. 원본은 변경하지 않음.
- malformed ECM 3건은 각 원본의 후행 행으로 기록; 분석 window 내/불명 경계 malformed는 fail-closed. 원본 삭제/보간 없음. shutdown RED 및 B final QA HOLD 유지.

## 정량 결과 (4회 평균)
| 구간 | RTF % | 접촉 쌍 평균 | tray 양성 지지 % | CPU초/sim초 | CPU 표본 범위 % | ruby CPU초/sim초 |
|---|---:|---:|---:|---:|---:|---:|
| TO_TABLE | 58.907 | 4.000 | 0.000 | 16.397 | 96.775 | 3.726 |
| TO_RETURN | 33.812 | 4.996 | 100.000 | 26.532 | 98.930 | 6.761 |
| TO_HOME | 58.132 | 3.999 | 0.000 | 16.706 | 97.679 | 3.803 |
| LOAD_PRE_5S | 36.693 | 5.000 | 99.986 | 18.825 | 81.339 | 5.044 |
| LOAD_POST_5S | 33.249 | 4.989 | 100.000 | 11.475 | 43.518 | 2.897 |
| LOAD_PRE_10S | 40.115 | 4.943 | 94.817 | 19.244 | 90.323 | 5.070 |
| LOAD_POST_10S | 33.473 | 4.994 | 100.000 | 20.277 | 76.327 | 5.165 |
| UNLOAD_PRE_5S | 53.613 | 4.448 | 44.769 | 10.086 | 59.828 | 2.493 |
| UNLOAD_POST_5S | 57.537 | 3.998 | 0.000 | 6.717 | 39.372 | 1.528 |
| UNLOAD_PRE_10S | 45.530 | 4.660 | 65.976 | 13.291 | 74.960 | 3.423 |
| UNLOAD_POST_10S | 57.974 | 3.999 | 0.000 | 12.812 | 76.380 | 2.896 |

LOAD ACK 직전 10s에 이미 적재 진행 및 정지 상태, 직후에는 주행 시작이 포함된다. UNLOAD ACK 직전 역시 식기 제거 진행. 정확한 service duration 및 solver/thread CPU는 UNKNOWN. stop→ACK는 LOAD 약 24s, UNLOAD 약 15s이며 서비스 단독 시간이 아니다. 자원 표본은 완전 관측 구간만 사용, PID+start_ticks 구분; 짧은 구간 및 종료 프로세스 CPU 누락 가능, 외삽 없음. CPU/시뮬레이션초는 관측 비용 하한 성격. 접촉 수는 solver constraint 수와 동일하지 않음. 경로/속도/적재/관측 교란 존재.

## 결론 및 P1
TO_RETURN 약 34% 및 적재 상태의 높은 단위 sim 비용은 4회 반복. 적재 물리 또는 관측 부하 가설 우선, 인과 미확정. P1 동일 정지 pose/world/render/센서에서 empty vs 3 dynamic dishes BAAB, 각 warmup 10 sim s 후 20 sim s 이상, native 표본 80 이상, drift ≤3pp, 개선 효과 ≥3pp. 기존 제품 안전/센서/물리 계약은 변경하지 않으며 P1은 진단 전용, 이동 금지. 새 실험은 fixture 구현 및 검수 후 별도 dispatch. ECM 추가 개발 동결, 최종 owner acceptance/main merge HOLD.

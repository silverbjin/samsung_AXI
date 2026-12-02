# P2 GUI 정지 관측 부하 비교 종료 및 독립 JOIN

- 실행 PIN 254960ecdc68a4dd5184025c78f657247e562bba, 독립 검수 PIN 86c190efcb9e079974c3ea4f4fa8ef51566f1bc5, SentinelX job_2ae0a5e35998, 종료 2026-12-02T23:22:57.734151+00:00, 450.75s, exit0.
- 실제 state SHA256 e7bfa394bdd5de650f42bb05fd88e197a8b1d18324f8b6124345007f5d4d7366 일치, 원본 100개 파일 해시와 Native/ECM 161969 steps 재검증. 동일 정규화 월드, 물리·정지 8/8 진단 PASS, lock 획득 및 Gazebo 잔존 검사 결과 없음.

| block | arm | Native RTF | ECM steps | shutdown |
|---|---|---:|---:|---|
| PROBE_OVERHEAD | METERED | 83.6552% | 20279 | RED |
| PROBE_OVERHEAD | CONTROL | 86.8899% | 20279 | RED |
| PROBE_OVERHEAD | CONTROL | 73.0811% | 20244 | PASS |
| PROBE_OVERHEAD | METERED | 71.5715% | 20260 | RED |
| POSE_TRANSPORT_EFFECT | POSE_OFF | 70.9024% | 20222 | RED |
| POSE_TRANSPORT_EFFECT | POSE_ON | 73.9486% | 20262 | PASS |
| POSE_TRANSPORT_EFFECT | POSE_ON | 72.1296% | 20201 | RED |
| POSE_TRANSPORT_EFFECT | POSE_OFF | 72.4902% | 20222 | RED |

계측 ON/OFF 차이 -2.3722pp, 반복 편차 13.8088pp >3pp: HOLD_REPEAT_DRIFT. Pose diagnostic transport OFF/ON 차이 -1.3428pp, 반복 편차 1.8190pp: SUBTHRESHOLD, 첫 블록 편차로 귀속도 HOLD. 제품 관측 비활성화 금지. 6개 metered arm의 scheduler stable identity runtime 51.981~62.285s, runqueue wait 0.103~0.154s, collector 최대 wall 11.29~12.46ms; solver 함수별 소요 시간 아님. 6/8 종료 후행 ECM malformed 1행, RED 보존. 최종 제품 QA 아님.

P3: 동일 T03→DISH_RETURN 경로와 동일 Nav2/센서/렌더/물리/관측을 유지하고 payload만 변경하는 진단 fixture를 설계·검증한다. 실제 제품의 LOAD/UNLOAD·승인·안전 계약은 우회하지 않는다. 별도 진단 authorization/STOP 검증 및 증거 필요, 빈 상태는 제품 인수로 인정 금지. P2 효과 미확정 상태에서 제품 코드 최적화 금지. ECM 추가 개발 동결, 640×480, 전체 센서 및 사용자 인수/main 병합 HOLD.

# SmartDish — RTF80 달성 후 제품 완성 및 인수 단계 전환

## 결정
기존 run435 실제 WSL2 GUI AI OFF 90.80% / 적재 86.46%를 제품 후보 기준으로 고정. 성능 최적화 및 광범위 DDS 연구 동결, 기존 1ms 기본값과 QA_FULL, 역사 HOLD/RED 보존. 기존 성공 CI와 주행 재실행 없음. 이번 작업은 원본 읽기 전용 검수 및 검수기 호환성 변경만 수행했다.

## 실제 인수 준비 검수
- 전체 원본 아카이브 SHA 및 182 파일 검증. 기존 Owner manifest, raw observation, startup, Nav2 recovery, wait, OFF no-AI 모두 PASS 범위 한정.
- 기존 정식 B/RTF reviewer는 diagnostic scope 거부, formal Shadow는 Owner projection 거부. 원래 실패 보존. 원래 final STOP reviewer의 E_FINAL_STOP_SAMPLE은 게이트 전에 7.047ms 수신된 원본 1건이 큐를 통해 소비된 것. 큐 전용 replay로 pre-gate 1건 제외, 51 post-gate callbacks, dwell 1.007990789s, 0.3s freshness 및 1s dwell 유지. Runtime 변경 없음.
- 기존 B no-goal은 RGB 원본을 요구하여 KeyError. MVP OFF 별도 카메라 계약 검수: 전방 센서 없음, tray640x480 trigger only, 259 heartbeat/214 mission coverage, DDS frame0 trigger0, max observer gap1.097347252s. 기존 geometry/map/plan arithmetic 유지, clearance bound 0.187593/0.289878/0.179456m 모두 >0.05. Native camera publisher denominator 미검증.
- 기존 Shadow history 재사용: 4252 history, 1822 heartbeat, 9 identity ACK, 세 구간 faults0, 140481 native Contact decode/failed0. 기존 formal Shadow gate HOLD 보존, B 독립 QA NOT_RUN, safety equivalence NOT_PROVEN. Diagnostic-only history PASS.
- 관련 75 regression PASS. 첫 partial checkout에 ai 미포함으로 collection 실패; 동일 PIN ai 복원 후 PASS. 새 실제 주행 없음. 검수기 3커밋 cfd44b37aa318af66d2c3ff52e6f9415eceeb1d3, c0bc923d857cb2f600069c50598bc06691239d20, f0da38fb1a7cec014375e789fb05cb705e2a9b7a.

## 남은 필수 게이트
정식 후보 실행 profile 구현, 기존 B strict per-session 계약에 2ms 및 AI OFF no-frame 원본 연결, formal Shadow/B 통합, 실제 수동 Owner TTY/GUI T03/visual acceptance. Post-route ECM 원본 손상 1행은 historical HOLD 유지, 새 인수 세션에서 정상 원본 수집(원인에 따라 최소 writer close 보완). Gazebo 종료 오류만 기존 사용자 정책상 진단 전용. DDS source denominator/effective QoS 미검증은 별도 HOLD로 표시하며 가드 완화 금지. AI ON은 기존 capture/STOP 원인부터 별도 범위, 모델 SHA/사용자 승인/실제 frame/추론 검수 필수. main merge 별도 명시 승인.

다음: READY_MVP_OFF_ACCEPTANCE_PROFILE_PREPARATION.

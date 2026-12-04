# P4-01 Native Contact 필드 직접 전달 — 컴포넌트 검수 JOIN 및 다음 단일 요인

## 범위 및 실제 증거
사용자 P3 추가 검수 동결/P4 승인. 이전 정식 BAAB HOLD, 3/4 JOIN, 두 B2 실패 원본 불변. 후보 PIN c02428d46b255f1cea36b643666841b8fe487e94, 기준 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6. Native CI47083388777: 23/23 modules, 신규4/4, DDS/Tk actual PASS, terminal PASS. 실제 3 ZIP SHA256/CRC 검증(증거 JSON). Local 신규4/4 PASS. 첫 replay는 ROS native library 검색 경로 누락으로 exit1, 기존 Jazzy LD_LIBRARY_PATH를 replay에만 지정하여 exit0. 실제 B1 native spool 479327행의 seq/time/각 CDR hash 및 spool SHA 검증, TO_RETURN 접촉 132508건 236750072 bytes. 기존 actual native library SHA 확인, 같은 입력을 baseline source와 candidate에 전달. 전체 ordered projection fields equality, 1000행마다 상태 동일, 최종 state/counters/receipt equality, contact fault none. TRAY_DISH66254, GROUND_SUPPORT264615. Raw recorder timestamps 기반 오프라인 비교이며 실제 SafetyInputState 수신 스트림 또는 주행 결과 아님.

| ABBA | CPU초 | wall초 |
|---|---:|---:|
| BASE | 1.329821131 | 1.329937227 |
| CANDIDATE | 1.089279256 | 1.089353245 |
| CANDIDATE | 1.101375496 | 1.101421643 |
| BASE | 1.328721893 | 1.32879566 |
평균 CPU 1.329271512 → 1.095327376s, 17.5994% 감소, 절대 0.233944136 CPU초. B1 전체 TO_RETURN wall215.01158s / observed process CPU1949.56s에 비해 절감량 작음. 전체 RTF 인과/개선율 미측정. 비선형 스케줄링 가능하므로 이 수치로 whole-system RTF 상한도 단정하지 않음. Goal-first: 이 작은 단일 후보만을 위해 장시간 실제 주행 추가하지 않고 후보 commit 보존, 제품/다음 비교 baseline에 무단 합산하지 않음. Component PASS이지 full matched runtime PASS가 아님.

## P4-02 기존 자산 재사용
실제 B1 static/live_nav2.yaml SHA 140d9f9f0c607dfabe9a9e15e44dbd4e97e7b3bbb12b4a126838e1c2b3da83c1, 기존 QW06 candidate()/verify() 실행 exit0 .65s. MPPI batch_size 2000→1500 (sample count -25%), 56 time_steps, .05 model_dt, iteration1, 기존 speed/accel/cost critics/smoother/기타 모든 YAML 값 동일. Canonical candidate SHA 006e958d56ebee2a0ef79f8fcaea8fa1e1a4f4fc424e8ee0f55aef6de7986d57. 실제 controller CPU 관측 B1 98.34s/TO_RETURN; 이 샘플 감소가 CPU 또는 RTF 25% 개선을 의미하지 않음. 제어 성능/경로/물리 회귀 검수가 필요하며 적재 병목 인과 증명 아님. 기존 runtime admission 경로 검토 후 독립 baseline 기준 단일 요인 wiring/CI/실제 loaded matched regression 진행. P4-01 코드가 현재 브랜치에 존재하므로 P4-02의 실험 런타임에서는 baseline 원본을 복원하거나 동등성 검증으로 혼합 요인을 배제해야 한다. 아직 신규 P4 시뮬레이션 0, 신규 AI repair0, no product acceptance, P3 frozen, P5/main/PR95 source unchanged. 현재 P4 후보가 실제 채택된 것은 아님.

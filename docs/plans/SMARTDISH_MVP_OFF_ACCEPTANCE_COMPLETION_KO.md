# SmartDish — AI OFF 제품 완성 및 인수 계획 (RTF80 이후)

## 원칙
run435 90.80% 진단 목표 달성. 제품 런타임 후보 PIN 0b4ebe7e5f004380cf58ca834a1fa893ca0fcf55, 원본 SHA256 b5d58a340a4ce3b7047549669b4b117f1437378d66e65662958bcdb9c405b9d3. 기존 1ms 및 QA_FULL 유지. 반복 성능 최적화, 신규 자동화 개발 PARK. 실험마다 no-motion/단일 host lock/1200초/비용 0/immutable SHA를 유지한다. AI OFF와 AI ON, 사용자 인수와 main 병합을 별도 판정한다.

| 단계 | 수행 | 완료 조건 |
|---|---|---|
| A00 원본 인수 감사 | 완료: 기존 strict gate와 MVP 차이 확인, queue STOP/카메라/Shadow 원본 재검수 | 182 SHA, 75 회귀 PASS, 원래 HOLD 보존 |
| A01 정식 OFF profile | 현재 우선. run435의 실제 옵션을 정확히 고정하고 diagnostic/delegated 전용 권한에서 수동 Owner TTY/GUI 경로를 별도 명시적으로 연결. Legacy 기본값 불변, UI 자동 클릭 금지 | 소스/manifest/실행기 preflight, 동일 sensor/physics/guard, CI PASS, 권한 부정 검수 |
| A02 정식 독립 QA | 기존 B geometry/계획/UUID/대기/LOAD/UNLOAD/STOP/물리/종료/AI OFF 및 Shadow를 명시적으로 승인된 2ms profile에서 검수. 신규 검수기 활용. 기존 1ms와 RGB 기본 검수 유지 | active 2ms exact continuity, 실제 원본 손상 금지, strict per-session B/Shadow/RTF PASS. Gazebo teardown diagnostic-only 외 오류 차단 |
| A03 실제 사용자 OFF 인수 | 승인된 exact release에서 직접 TTY 동의 및 GUI T03 클릭 1회. 사용자 시각 확인. 동일 실행에서 RTF/safety/물리/기능/원본 독립 QA | 전 구간/ALL >=80%, 3 Goal/STOP, 동적 3개 LOAD/UNLOAD, AI 0, clean writer, user acceptance separate |
| A04 AI ON 제품 완성 | 기존 capture/STOP HOLD 분석, 640x480 실제 1장, 실제 private model exact SHA 및 제한 사용, 직원 확인/실패 안전 계약. OFF 성과 독립 유지 | 실제 ON mission 및 strict QA, AI ON 기능과 모델 성능 분리 |
| A05 인수·병합 | 배포 가이드, 최종 exact PIN/PR diff 검토 및 사용자 명시 승인 | 인수 원장 및 별도 main merge 승인, 기존 historical evidence 유지 |

A01/A02는 병렬 가능한 코드 검수만 하고 실제 host 작업은 한 번에 하나. A03 이전에 동일한 RTF만 다시 확인하는 테스트 금지. 원래 diagnostic receipt를 formal QA나 manual user receipt로 재라벨하지 않는다. 실제 수동 인수가 필요한 시점만 사용자 개입 요청. 추가 연구(BAAB, DDS root cause, 원본 종료 진단)는 제품 필수 안전/증거에 영향 있는 경우만 수행한다.

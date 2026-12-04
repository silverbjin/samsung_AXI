# SmartDish MVP — RTF80 제품 우선 개발 방침 (2026-12-04 KST)

이 문서는 기존 MVP 인계문의 자동화 동시 완성 요구와 충돌하는 경우 최신 우선순위 지침으로 적용한다. 신규 오케스트레이터 개발은 제품 완료 후 PARK. 기존 Receiver/Reconciler/HISTORY_FIRST/CI/원본 회수 및 승인된 Copilot/SentinelX/Watchdog 기능은 활용하되 미연결 경계는 기존 권한 내 직접 구현·검수·CAS 기록으로 처리한다. 자동화 설정/지침 변경 가능; 소스/워크플로우 확장 및 무인 3회 인수 조건은 제품의 선행 gate가 아니다. 자동화 실증 0 full repair cycles를 제품 성공으로 표시하지 않는다.

## 실제 현재 상태
- Product HEAD 269b9d25c2cbe83e38bc62c26113d81efeba1286, controller 8d299cabe78b04becd0cef662c6479cebebbdf0b (작성 직전). G00 설계 완료, G01 component PASS 및 Native 부분 성과, G02~G07 NOT_RUN. 신규 MVP 전체 경로 RTF 미측정. 기존 P4 A ALL_ACTIVE 42.0542%는 참고이며 목표 80%와 같은 환경의 전체 경로 비교가 필요.
- Native 47257370965: TO_TABLE 910 original pose, LOAD 3 ACK, 640x480 frame1, QW08_STOP_OR_AUTHORITY RED. Same header Odom gap423.933/409.452ms, clock356.100ms for +1ms sim, scan515.234ms; source/send root cause unresolved. G01 AI ON 전체 승인 HOLD. 동일 isolated executor 개발/주행 반복 금지.
- R08 camera trigger matched RTF45.7368% vs45.9386% baseline (-0.2018pp); 요구 기능과 성능 효과를 분리. P4 native ingress component CPU -62.935%, full route HOLD; persistent executor isolated spin CPU -1.732% PARK; GUI screen RTF ~100% 양쪽, 제품 효과 미확정 PARK.

## 우선순위 및 종료 조건
1. G01 보존: 일반 AI OFF 촬영/추론 0, 실제 LOAD/UNLOAD 및 STOP/CM/UUID/동적 3개 유지. G01 AI ON capture 문제는 별도 HOLD로 보존하고 기존 소스/이력의 범위 한정 조사만 수행. AI OFF 성능 경로가 독립적으로 안전 계약을 만족하도록 실제 실행 계약을 검수한다. 이미 확인한 부분의 반복 금지.
2. G02~G04 중심: QA-only ECM/Recorder/Safety Shadow 및 중복 관측의 경계 감사와 최소 profile 후보를 우선 결합. 이동 중 dish 상세 pose와 고빈도 정상 contact는 실제 안전 권한 확인 후 분리; LOAD/UNLOAD 및 낙하/충돌/신선도/fail-closed 최소 계약 유지. 기존 실시간 안전 gate 제거는 동등 또는 승인된 대체 및 부정 검수 전 금지. QA_FULL 원형과 기존 원본 유지. 단순 writer 미세 최적화나 새로운 대규모 인프라 금지.
3. G06 가능한 조기 측정: WSL2 GUI AI OFF 전체 경로, 동일 scene/robot/Nav2/sensor/물리/경로 fingerprint 및 native sim/steady RTF, 구간별/ALL_ACTIVE, CPU, STOP/UUID/실제 식기 상태. 목표 80%; 미달 시 가장 큰 남은 부하만 수정. 3pp 이하 선택 최적화는 실증 범위와 비용에 따라 PARK; 기능 필수 계약과 별개. 안전 실패가 있으면 측정값은 부분 결과로만 사용.
4. G05 GUI 크기, persistent executor, native full ingress 추가 개발은 큰 병목으로 입증될 때만 재개. G07 AI ON actual capture/추론/승인/전체 미션 및 Owner 최종 인수는 제품 출고 전에 필수.
5. HISTORY_FIRST, WSL2 GUI, 640x480, 기존 safety/physics/Nav2, 1200s SentinelX/lock, 비용 0, non-force CAS, P3/P4/MPPI/ECM historical HOLD/RED 및 main 보존. RTF80 전 성공 주장 금지. 실제 불가한 작업만 HOLD하고 가능한 독립 제품 작업은 계속한다.

다음 실행은 현재 원장의 common stall 증거를 기존 자산으로 짧게 점검한 뒤 RTF-first AI OFF admission 및 G02~G04 경량화 범위 감사에 집중한다. 신규 실제 주행·코드 변경·제품 인수는 이 지침 커밋에서 수행하지 않았다.

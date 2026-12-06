# SmartDish HISTORY_FIRST 장애 복구 계약 (2026-12-04)
적용: MVP G01~G07 및 U04~U09, Native CI와 승인된 Local. 기존 QW/P3/P4 원장과 증거는 동결한다.
1. FIRST_RED: 원본 artifact SHA/CRC, source/run/attempt/job, first fault, UUID/phase 및 독립 terminal JOIN을 우선 확정.
2. HISTORY_AUDIT: 현재 제품 HEAD, main, 통합 및 관련 기능/실험 브랜치에서 정확 오류 및 의미상 동일 boundary를 검색한다. git log --all -S/-G, git branch --contains, git merge-base --is-ancestor, git show SHA:path, git diff SHA HEAD -- path, git compare와 보고서/실제 검수 결과를 사용. 모든 커밋을 재실험하지 말고 가장 의심되는 증거부터 좁힌다.
3. 분류: MISSING_INHERITANCE / PRESENT_INACTIVE / PRESENT_DIFFERENT_BOUNDARY / NEW_UNRESOLVED. 동일 이름만으로 원인 동일 판정 금지. 후보 SHA, 경로, 기존 테스트/실증 범위, 현재 bytes/ancestry와 활성 여부, 채택/배제 근거를 기록한다.
4. 먼저 기존 검증 자산의 최소 포팅 또는 기존 옵션의 범위 한정 연결. 기존 기준과 QA_FULL, CM/STOP/UUID, 원본 timestamps, RTF 목표 불변. 대체 안전 권한을 임의 부여하지 않는다. 이미 PASS한 범위 반복 금지. 새 모델 호출은 독립적으로 필요한 경우에만 기존 Free 계약으로 승인한다. 명확한 기존 자산 재사용에는 Copilot 0.
5. 독립 회귀/negative 검사, 변경 경계 실제 검수, 원장/교육용 보고서 CAS 커밋. 실제 terminal→receiver→history audit→다음 작업, 예약 Watchdog은 보조. 신규 실제 live transport, 실제 AI repair, 제품 인수는 각각 집계한다.
6. 미JOIN/활성 run/claim 우선 처리, 공유 host lock·권한·비용 준수. 무단 전체 브랜치 병합·force push·안전 임계값 완화·과금 fallback 금지. 기존 해결 방안이 다른 경계라면 그대로 적용하지 말고 차이를 근거로 최소 새 후보를 검수한다.

# P3 route-match 진입 구현

기존 A04 run_missions는 실제 empty/loaded TO_RETURN, Nav2 UUID, CM/STOP 및 transfer 증거를 지원하나 CI_ISOLATED_DIAGNOSTIC_ONLY 범위이다. Owner 제품 실행기에는 별도 product_session 및 승인 조건이 존재한다. 이를 우회하지 않는다. 먼저 독립 P3 비교 게이트와 기존 A1 원본 기반 경로 reference를 구현한다. BAAB 신규 arm만 인정; 동일 runtime/fingerprint/목표/UUID·STOP·ECM·안전 독립 검수, 80 samples, clock agreement, drift≤3pp/effect≥3pp. 경로 시작·끝 0.10m, arc-length 101점 최대 0.25m, 상대 길이 5%는 진단 매칭용 제안 기준이며 제품 안전 조건 변경이 아니다. 기존 R08 reference는 신규 P3 arm으로 승격하지 않는다. 신규 모션 검수기는 CI-only 계약을 보존한 별도 진단 scope 및 실제 safety admission 확인 후 dispatch. 

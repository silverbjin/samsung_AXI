# P3 진단 런타임 진입 사전 검수

기존 A04 run_missions는 CI 전용이고 Owner 제품 실행기는 별도 승인/3-leg FSM/LOAD·UNLOAD 계약을 요구한다. 기존 실행기를 수정하거나 CI 환경을 위장하지 않았다. 이번 변경은 read-only 사전 검수 구성 요소이다. P2 원본 state SHA, 고정 reference SHA, stage/policy/640×480/RTF80/진단 HOLD를 대조하고 BAAB 순서를 산출한다. 성공해도 motion_authorized=false, product_acceptance=false. 실제 WSL2 runtime 실행 또는 안전 진입 허가는 아니다.

로컬 synthetic 단위 테스트 8/8 PASS. Owner 원본 state의 첫/끝 필드와 reference 원장 확인. 실제 고정 PIN 원본에 대한 전체 preflight CLI 및 Native 공통 CI 결과는 아직 미확정. 다음: CI JOIN, 독립 P3 runtime 구현(Owner 기존 동의와 모션 안전 경계를 보존), 실제 no-goal preflight 및 lock/idle 검사 후 신규 arm 순차 실행. 기존 종료 RED 유지, AI ON·main 병합 없음.

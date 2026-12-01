# 환경별 timing 정책 — 주니어 개발 보고서
WHY: 이전 Owner NAV_TIMEOUT240s와 RTF 저하, native CI 실제 OFF 3-leg/B 성공과 shadow 1건 실패를 분리한다. Linux도 hard RT가 아님. WHAT: verified Owner admission 경로에서 A/D navigation budget 동기 480s, mission1600s, startup phase90s, supervisor1900s; CI/default 기존 값 유지, FSM 480은 명시 Owner flag에만 허용, 안전 및 서비스 deadline 변경 없음. HOW: 단일 immutable TimingPolicy, session/supervisor receipts, existing require_owner/token checks, 기존 scope. TEST: 신규 2 unit + 기존 D FSM/supervisor, syntax CI; 결과 미확정. LIMIT: 후보 budget은 개발자 선정, Owner 실제 실행 전 전체 CI 검수/인수 필요. TF pair .549s native CI RED는 별도 해결. [정책](../../../plans/product_recovery/architecture/SMARTDISH_ENV_TIMING_CPP_POLICY_KO.md).

RESULT: timing policy Run46584025958 PASS 신규2 + 기존28, WSL2 실물 인수 NOT_RUN. 후보 수치/범위 유지.

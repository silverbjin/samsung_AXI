# SmartDish Remote QA MVP — Owner 승인 2026-12-01
상위 [G06-PERF 명세](SMARTDISH_G06_PERF_DEVELOPMENT_SPEC_KO.md), [관측/성능 계약](SMARTDISH_OBSERVATION_PERFORMANCE_CONTRACT_KO.md), 기존 safety/Owner admission 유지. PR #73, branch feat/smartdish-e-observation-performance. RQ는 PERF 개발 보조 수단; 별도 플랫폼 구축 금지. Ch15 동결 MVP의 최소 권한/고정 요청/receipt/무결성 설계만 재사용; Ch15 예약 작업이나 시간 설정 변경 호출 금지.
## 운영 전제
Target DESKTOP-EDHHFAG Windows / Ubuntu-24.04 WSL2 / RTX3060. SentinelX Free 1 active host, 현재 DESKTOP-4B51LPI active. 기존 등록/데이터 삭제 금지; 사용자가 기존 Agent 연결 일시 해제 및 target 연결. 기존 Agent가 있으면 재연결 우선. 새 등록 코드는 채팅으로만 제공, 저장소에 저장 금지. 활성 slot 및 capability 재확인 전 target 명령 금지.
고정 operation, explicit host_id, source SHA 및 script SHA256, unique run_id, 중복 차단, bounded timeout, receipt. 권한 변경은 실제 target policy 감사 후 최소 범위만 승인. 일반 shell/root/OS 시간/서비스/방화벽/전역 WSL 종료/자동 업데이트/사용자 파일 수집 금지. 원본 evidence ext4/local 유지, 공유 workspace는 diagnostic receipt/compact only. Private checkpoint 전송/자동 staff approval 금지.
## RQ-01 — Host readiness (PERF-02)
scripts/smartdish_remote_qa/setup_owner_readiness.ps1: 고정 15 read-only Windows WSL probes, target guard, 15s per call, no product launch, stdout/unique JSON SHA256 in %LOCALAPPDATA%/SentinelX/workspace/SmartDishRemoteQA. Distro query 실패 시 중단. 미확정 HOLD. No persistent task/allowlist/config change. L0 native Windows syntax + selftest. 실제 target connect, remote file access, receipt hash 검증 필요. No RTF/acceptance PASS.
## RQ-02 — Minimal dispatch (PERF-02/03)
기존 SentinelX 허용 기능 우선, 고정 읽기 전용 runner, generic shell 금지. 부족하면 actual policy audit 후 limited interactive task 또는 좁은 명령만 추가. immutable reviewed script, enum readiness/replay/approved no-motion diagnostic, exact host/sha/run/profile/receipt. No arbitrary path/argument; lock/unique claim; terminal receipt/cleanup. No automatic motion; TTY/GUI/explicit consent 유지. actual remote smoke, replay/tamper/timeout/busy/wrong host negative. 필요한 경우에만 task 추가.
## RQ-03 — Common performance probes (PERF-02~06)
기존 ResourceProbe 및 baseline parser 재사용. Native world stats, /clock, thread CPU, PSI, 지원 GPU metrics, producer/bridge/receiver rates, bounded queue counters; 동일 환경/phase 비교 및 계측 overhead. safety disable, timeout/physics/rate 완화 금지. L0/L1 및 필요한 targeted actual; 증거 재사용.
## RQ-04 — Result retrieval (PERF-02 minimal, PERF-07 full)
Receipt identity/hash/exit/cleanup, full local 원본, compact diagnostic only. SentinelX 허용 workspace 경로만 조회/export; private assets 금지. B strict QA 유지. Background job 결과 job id 회수; ChatGPT 대화 종료 후 자동 개발 약속 금지. 무료 범위; MVP freeze 및 수동 SHA-pinned fallback 유지.
## 상태
RQ-01 후보 구현, Windows CI 및 실제 target 검수 pending. RQ-02~04 planned; PERF-02 HOLD, 이후 순차 진행. 각 단계 교육용 md/결과 함께 커밋. PERF-08 실제 Owner 인수/명시 승인, main 병합 별도 승인.

RQ-01 v2: ROS Jazzy vendor 패키지 및 sourced fixed gz version query; default renderer와 process-local D3D12를 각각 기록. 선택된 D3D12 probe는 실제 product runner의 환경 일치 확인을 대체하지 않는다. 기존 RQ-01 v1 HOLD 증거 보존.

2026-12-01 RQ-01 actual target readiness PASS (15/15, receipt/hash and CI verified), see RQ_01_EDU_KO.md; default renderer remains software, process-local D3D12 verified. RQ-02 READY, no permission expansion; actual product configuration and performance not yet proven. Prior HOLD/CI FAIL preserved as history.

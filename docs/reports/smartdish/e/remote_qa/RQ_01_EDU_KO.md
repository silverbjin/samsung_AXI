# RQ-01 — Owner 연결 준비 및 읽기 전용 Readiness (주니어 교육용)
## WHY
PERF-02 원본 replay PASS, same host native RTF/CPU/GPU/producer/queue 미확보. SentinelX Free 한 슬롯; DESKTOP-4B51LPI active, DESKTOP-EDHHFAG 미연결. 다른 PC 성능 대체 불가.
## WHAT/HOW
Ch15 동결 MVP/설치 명세 검토 후 최소 권한의 SmartDish read-only PowerShell 후보 구현. Host guard, WSL inventory 및 13개 고정 probe, per-call 15s bound, explicit UNKNOWN/HOLD, JSON unique receipt and SHA256 in SentinelX workspace. 로봇/서비스/시간/agent policy/task 변경 없음. WSL은 일반 읽기 전용 조회로 시작될 수 있음. 등록 코드는 저장하지 않음.
## TEST/RESULT
Windows L0 workflow syntax + selftest (host, fixed probes, missing, nominal fixture, root, software renderer) 준비. CI pending, 실제 WSL/GPU/remote host 검수 아님. Owner connect 및 receipt hash pending. RQ-01 candidate/HOLD, PERF-02 HOLD.
## NEXT
User target 연결 후 capability 확인, 최소 RQ-02 dispatch 및 RQ-03/04 필요 범위. 실제 PC 설정 변경·제품 실행·새 권한 부여 없음. 기존 Ch15 호스트/자료 보존.

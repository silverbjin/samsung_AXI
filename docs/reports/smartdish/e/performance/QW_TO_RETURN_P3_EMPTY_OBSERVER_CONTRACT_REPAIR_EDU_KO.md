# P3 방안 A — EMPTY 관측 계약 수정 후보

사용자 승인에 따라 제품 PR94에서 직접 수정. PR95 live 비활성 상태이며 AI repair로 집계하지 않음. 기존 A1 ARCH_CHANNEL_BIND_REJECTED 실제 원본 및 B1 정상 영수증 보존. 기존 제품 TO_RETURN 3 IDs 유지. P3 runtime의 이미 검증된 release를 shadow config에 전달하고 child가 owner observation 및 동일 고정 release를 독립 재검증, 일치할 때만 승인된 EMPTY arm의 TO_RETURN 0개를 허용. 모든 9개 identity events/실제 bind 및 negative cases 테스트 추가. 실제 제어 guard, freshness, STOP, 물리, reviewer 및 compare() 동일 PIN 계약 변경 없음. Native Qualification 요청; 아직 결과 없음. 새 PIN은 runtime workload 변경이므로 원칙적으로 새로운 동일 PIN BAAB cohort 사용, 기존 B1을 새 PIN으로 재표기 금지. CI 및 Local 컴포넌트 결과 JOIN 후 실패 claim 종료/새 claim. AI OFF/640x480/RTF80/shutdown RED/owner HOLD 유지.

## 첫 CI 실패 및 수정
CI 47052030378: 기존 21/21 modules PASS, 신규 module import numpy missing, DDS/Tk skipped. 실제 contract/terminal ZIP SHA256 및 CRC 검증. 기존 motion/clearance import에 필요한 NumPy/SciPy/Pillow를 Native contract job에 고정 버전으로 추가; 기존 테스트 및 실제 런타임 로직은 이 수정에서 변경하지 않음. 회귀 재실행 요청.

## 두 번째 CI 및 Python 환경 수정
CI 47052302308: install step success, 기존 21/21 PASS, 신규 module numpy import fail 반복. Contract/terminal ZIP SHA256 및 CRC PASS. Qualification subprocess는 PYTHONNOUSERSITE=1; user-site 설치 경로 배제 가능성. 설치 위치의 원인은 아직 직접 확인하지 못함. 별도 runner-temp venv로 install/import smoke/main/subprocess interpreter를 통일하고 PYTHONNOUSERSITE 유지. 신규 실행 요청. Runtime과 safety gate 수정 없음.

## 세 번째 CI 및 Local JOIN
- 실행 PIN 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6. CI47052586186 실제 3/3 jobs success, run_attempt1; contract artifact 15693088028 (23 members), DDS/Tk 15693955321 (actual event received4/render3/duplicate1/file wake1/goals0), terminal 15692479191. SHA256/CRC 3/3 검증 및 source/run/contract identity 확인. 기존 21 모듈 및 신규 모듈 모두 PASS, 신규 7 tests PASS (실제 LiveSafetyInputs.bind/IdentityInbox, 단위 scope mock; 실제 ROS 주행 검수는 아님).
- 동일 PIN Local WSL2 compile 및 6 test modules 63/63 PASS, exit0 6.98s, 기존 host D3D12 NVIDIA RTX3060, lock 관측 가능, SentinelX running/orphaned 0. 실제 exclusive lock은 launcher에서 확보. 기존 A1 실패 claim 종료 2026-12-03T06:50:28.614Z, CLOSED_TERMINAL_FAILURE_PRESERVED_NOT_JOINED. 실패 archive/관측 RED/탐색 증거 보존. B1 기존 정상 JOIN은 historical release에 보존. 기존 정식 동일 SHA 비교 조건에 따라 새 cohort P3_OBSERVER_REPAIR_7ad6a887 구성. 새 코호트 B1부터, 기존 성공 결과를 새 PIN으로 재표기 금지. 실제 live identity ACK9/9, observer clean, raw QA 및 BAAB 아직 미실행. 제품 인수 HOLD, shutdown RED 기존 계약 유지. PR95/main 수정 없음. 직접 제품 수정으로 actual AI repair 0.

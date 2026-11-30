# E DBG-39 — 작업 범위 재정렬 및 실행 PIN 동등성 (2026-11-30)

## 사용자 승인 정책
환경 안정화는 E 범위 밖, 기록만 보존. Owner 실제 진단 20261130T025014Z-3895 및 20261130T030218Z-4098: Raw/QPC 정합, Monotonic 평균 -1.4346%, tick 변화와 상관, Realtime 6회 전진. 보정 주체/기존 CI 실패 인과 미확정. E에서 NTP·커널·Windows 설정 변경, 추가 환경 진단/복구 금지. 기존 제품 안전 가드, UUID, 물리 증거, 정지, deadline 불변.

R4 e2afd5200e4addf3517e349394570dfd2964b2c3 ordinary [46341019152](https://github.com/silverbjin/samsung_AXI/actions/runs/46341019152) 실제 3/3 및 독립 QA 3/3 PASS. stress [46341019123](https://github.com/silverbjin/samsung_AXI/actions/runs/46341019123) block PASS, recover FAIL, 강건성 이슈로 이관, 성공으로 변경 금지. DBG37 isolated DDS PASS 보존. 동일 원인/가설 없는 반복 실행 금지. 환경·제품·인프라·검수기 오류 분리, 영향 경계만 재검. DBG39~42 진행; DBG43 및 L3 별도 검수, main HOLD.

## 발견 및 수정
기존 bootstrap private --run/--preflight가 역사적 PIN 103d13be...를 고정 사용, 최신 synthetic PIN과 불일치. 역사적 릴리스 보존. 새 bootstrap은 동일 BOOT_PIN에만 연결하며 private run/preflight는 SMARTDISH_E_OWNER_RELEASE_SHA가 명시적으로 동일해야 시작. 최종 private 출고 승인 아님. C installer 고정 PIN 및 C guard blob, 실제 checkpoint SHA, 기존 owner consent, detached checkout self-byte 비교 모두 유지. 설치 제품 모듈은 byte equality에 더해 지정 package prefix 내부 경로 요구.

CI/Owner의 공유 session() 및 A/C/D source 확인. CI Xvfb/llvmpipe/CI double/자동 test approval, Owner WSLg/실제 C process/수동 승인 차이 명시. 동일 기능 계약이지 동일 환경이라는 주장은 금지. 독립 CI L1에서 동일 installed origin 검사 및 실제 CPU synthetic ResNet18 + 실제 DDS frame/capture/request/result 수행. 물리 미션/Owner L3 성공과 구별. 결과는 다음 CI 종료 후 기록.

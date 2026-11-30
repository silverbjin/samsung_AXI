# G05 Owner nominal 관측 및 로컬 QA 경계 구현 후보
## WHAT / WHY
G06의 OFF/fixture/private 세션에서도 CI에서 사용한 raw recorder 및 nominal shadow를 읽기 전용으로 실행하고 원본 B/관측 증거를 함께 검수해야 한다. 기존 CI admission을 우회하지 않는다.
## HOW
Owner 전용 명시 release SHA, 실제 WSL kernel/TTY/GUI, local DDS domain/partition, 기존 mode consent, exact supervisor token, CI/negative/preaccept fixture 충돌 거부. Parent/child가 각각 실제 require_owner 및 admission을 검증하고 child receipt를 독립 reviewer가 비교한다. 기존 Guard 유지, no motion authorization. Owner common input manifest는 local robot/Nav2 source bytes, tracked source, installed hashes, dpkg versions, plugin hash 및 실제 GUI/launch resolved hashes를 묶는다. CI 환경과 같다고 주장하지 않는다. Owner runner는 strict B, raw, nominal shadow 및 manifest를 기존 verifier로 검수한 뒤 QA tar + SHA를 별도로 봉인한다. FAIL/HOLD는 archive review 결과에 남긴다. 모든 실행 mode에 명시 release SHA 요구; private/fixture/Off 분리, 추가 AI 호출 없음.
## TEST / LIMITATION
L0 admission/negative tests, 기존 Owner 모드 회귀, 과거 actual ON raw/shadow exact replay, CI archive→Owner HOLD, 기존 실제 DDS/IPC nominal production child fixture. 실제 WSL2 GUI/Owner observation 성능 또는 private 모델은 아직 미검증, G06에서만 검수. 기존 physical evidence를 반복하지 않는다. 결과 확인 전 release HOLD.
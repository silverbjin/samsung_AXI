# MVP WSL2 종료 증거에서 Level 5 호출 연결

기준 자동화 커밋 `a26ea912eae9d1911e2934c150a8a88d062ba6d8`. 실제 기존 주행 `20261205T004811Z-306026`, SentinelX `job_4ea230b23e61`, 제품 증거 커밋 `22caf90f3ca20443382148e4cf1830548c17fe66`을 재사용합니다.

WSL2 종료 단계에서 정확한 제품 증거의 소스·Job·Run 및 로컬 terminal/독립 검수 해시를 확인하고, 기존 GitHub 인증으로 검수 Relay를 호출합니다. 전송 의도를 먼저 디스크에 기록하고 종료 후 검증된 ACK ZIP을 기록합니다. 응답이 끊기면 같은 컨트롤러 PIN의 Run을 조회해 복구합니다. 기존 도착 원장을 다시 쓰거나 새 주행을 시작할 권한은 부여하지 않습니다.

`python3 -m unittest discover -s tests -p 'test_smartdish_mvp*.py'` 27개 PASS. ACK 저장 재호출, POST 응답 손실 이후 복구, 다른 ACK·HEAD 거부를 검증했습니다. 기존 실제 종료 증거로 연결을 검수하면 이미 확보한 주행을 반복할 때 발생하는 변동과 비용을 피할 수 있습니다. 별도 SentinelX Hub 푸시 콜백 실증은 이 WSL2 발신 경로와 구별합니다.

실증 PASS. 새 읽기 전용 SentinelX 검수 `job_27ac30d77509`가 보존된 실제 terminal과 독립 검수 파일을 대조해, 작업 내부에서 [Relay Run 47459363966](https://github.com/silverbjin/samsung_AXI/actions/runs/47459363966)을 생성했습니다. 실행 시간 30.49초입니다. 첫 호출은 `ACK_STORED`와 `DUPLICATE_NOOP`, 두 번째 호출은 동일 Run의 `ACK_ALREADY_STORED`를 반환했습니다. ACK ZIP SHA256 `31474cd08fd2155d244bcf31152ff6dfa53aa1f2f222b42be99161cdc42e7b95`. 새 주행 0회, 기존 종료 증거를 사용했습니다. 이번 연결은 승인된 증거 커밋이 준비된 경우에 적용합니다. SentinelX Hub 자체의 푸시 콜백과 신규 실행의 증거 커밋 자동 생성은 별도 범위입니다.

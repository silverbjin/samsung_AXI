# P3 Owner lock 전파 사전 디버깅

코드 검토로 기존 supervisor의 Popen 기본 close_fds가 신규 NO_GOAL 모드의 fd 7을 전달하지 않는 문제를 확인했다. 기존 제품/CI 경로는 pass_fds=()를 유지하며, P3 Owner NO_GOAL에서만 동일 잠금 파일 inode를 확인하고 fd 7을 전달한다. POSIX 실제 하위 프로세스 상속과 동일 파일의 별도 열기 충돌 테스트를 추가했다. 이전 CI 46997156181은 보존; 새 SHA 공통 CI로 검수한다. 모션은 여전히 하드 차단한다. 제품 인수 HOLD.

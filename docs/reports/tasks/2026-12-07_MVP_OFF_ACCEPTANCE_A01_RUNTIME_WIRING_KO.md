# A01 정식 AI OFF 런타임 연결

- 기존 제품 Owner runner와 수동 TTY/UI를 재사용한다. 별도 진단 claim, SentinelX 자동 클릭, CI 역할 위조는 금지한다.
- 정식 프로파일 요청을 2ms Bullet / Contact bridge / MPPI1500 / native ingress depth16 / STOP RELIABLE32, writer64 / solver [12,13]로 매핑한다.
- 기존 실행 경로의 shared admission과 원본 safety/STOP/FSM 경계를 재사용하며, 별도 A02 release가 없으면 build/launch를 차단한다.
- 원본 1ms·진단 경로는 변경하지 않는다. 물리 QA_FULL은 A02에서 2ms에 맞게 독립 검수할 필요가 있다.
- Owner WSL2 신규 프로파일 단위 테스트 및 native receiver Release 컴파일 PASS. 실제 주행하지 않음.
- native binary sha256: 937b916422640fce389e71acfd969777e74d5b41a8d6d6ace104793075909182
- 본 커밋은 A02 release가 없어 실행할 수 없으며, 사용자 인수 HOLD이다.

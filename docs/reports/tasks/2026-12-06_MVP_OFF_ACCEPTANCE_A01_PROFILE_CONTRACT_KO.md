# A01 — AI OFF 정식 인수 프로파일 계약 선행 구현

run435의 immutable release와 당시 Claim을 직접 조회하여 2ms, Bullet, Contact bridge 분리, MPPI 1500, native depth16, STOP RELIABLE reader32/writer64, solver [12,13], QA_FULL 및 기존 최적화 플래그를 검증하는 읽기 전용 프로파일 계약을 구현하였다. 신규 정식 후보 이름은 MVP_OFF_ACCEPTANCE_V1이다. 이전 진단 scope의 실행 권한은 가져오지 않는다.

Owner 수동 실행 요청의 TTY/WSL/GUI/비root 검증과 위임/CI/진단/외부 최적화 옵션 충돌 거부를 독립 함수로 작성하였다. 이 함수는 아직 실제 실행기와 연결하지 않았고, 어떠한 동작 권한도 부여하지 않는다. 기존 1ms, legacy UI, 기존 안전 가드는 수정하지 않았다.

- WSL2 독립 임시 checkout에서 신규 단위 테스트 14개 PASS, 실제 immutable Git 원본 조회 preflight PASS.
- 첫 시도 workflow 문자열 치환 오류, 두 번째 시도 commit exit128. 두 시도 모두 테스트와 preflight는 성공했으나 커밋되지 않았다. 줄 단위 workflow 삽입 및 임시 checkout 전용 Git identity로 복구.
- 기존 I5 component workflow에 신규 단위 테스트 추가; 새 워크플로/새 자동화 기능 없음. CI는 별도 exact commit 종료 검수 필요.
- 기존 run435 90.80%와 historical HOLD/RED 보존. 실제 주행 없음. 사용자 인수 미완료.
- 다음: 수동 Owner 실행기/런타임 연결, 진단 전용 route/probe/native ingress/bridge 조건에서 정식 권한과 공유 설정 분리, preflight/negative test 이후 A02 strict QA. A01 전체 PASS 아님.

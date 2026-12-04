# P3 고정 PIN 진단 런타임 — 1차 구현

P3 전용 NO_GOAL 실제 런타임을 기존 Owner OFF 진입기와 연결한다. 기존 CI 전용 A04 범위, 제품 D FSM, AI ON 및 일반 제품 인수 조건을 변경하지 않는다. 동일 맵·센서·기존 CM lease·TF/Scan ingress·Native recorder·독립 관측 startup·실제 A 물리 ready receipt를 재사용하고 모든 외부 goal command를 거부한다. 기존 delegated-d.lock 상속 확인, 다른 Gazebo 실행 검사, 원본 종료 RED 유지. 제품 독립 QA 실행과 제품 verdict는 P3 scope에서 제외하며 별도 독립 리뷰가 필요하다.

RouteSequence는 신규 BAAB arm의 실제 UUID, leg 순서, LOAD/UNLOAD 3개 동적 entity ACK와 STOP의 상태 기계를 구현한다. 아직 이 상태 기계를 실제 모션에 연결하지 않는다: ROUTE 환경값은 하드 차단한다. CI 및 실제 no-goal 확인 이후 모션 어댑터·독립 raw reviewer를 구현/검증한다. 신규 synthetic 테스트 8개 추가, 실제 테스트 결과 미확정. ECM 추가 개발 금지, P3 모션 0회, 제품 인수 HOLD.

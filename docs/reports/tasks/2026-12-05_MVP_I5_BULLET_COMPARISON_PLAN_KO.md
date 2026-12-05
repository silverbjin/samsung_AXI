# I5 Bullet 실제 성능 비교 — ODE 동일 조건 검수 계획

DDS 활성 주행 개선 검증 2회 증거 재사용. 기존 ODE 기준 48.4554%, Bullet 53.8214/53.7091%, 평균 53.7652%, 적재 35.9666→44.9420%. 기존 ODE BEST_EFFORT STOP Depth5 vs Bullet RELIABLE 교란과 contact probe 차이를 제거한다. 새로운 실제 ODE는 Bullet과 동일한 1ms DART step, contact stride100, RELIABLE STOP, LOCALHOST, MPPI1500, GUI, Native depth16, diagnostics를 적용한다. 유일한 의도된 물리 차이는 collision_detector=ode. 기존 Bullet 2회 재실행 금지. World/manifest guard 유지. 실제 RTF와 route match, STOP, DDS, 물리 증거를 독립 확인한 후 Bullet 진단 후보 승격 및 P00으로 전환한다. Passive pose 마지막 행 잘림은 별도 종료 blocker, 원본과 엄격 HOLD 유지. 제품 기본값이나 main 변경 없음.

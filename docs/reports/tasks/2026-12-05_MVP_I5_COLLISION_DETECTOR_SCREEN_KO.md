# I5 DART collision detector 격리 최적화 선별

원본 SDF, 질량, 마찰, 관성, 동적 식기 3개, 1ms step, max contacts10000, DART Solver 동일. 동일 archive geometry, GUI/render/ROS 제외, motion 없음. 명시적 후보 physics tag의 detector 외 구조 동일 및 normalized hash 확인. 원본 implicit detector ODE 실제 ABI 확인. 3 arms each 3000 steps; settled 1500 steps, contact result 10-step sampling 150 each. 독립 원본/shape hash/graph/pose 검수 script_job_4b79876911704850953ce1f2585cd2fb. 제품 자체는 변경하지 않음.

| Detector | Solver CPU μs | World CPU μs | Contacts/step (sampled) | Connected support samples | Screen |
|---|---:|---:|---:|---:|---|
| ode | 532.623 | 565.832 | 30.55 | 150/150 | PASS scope only |
| bullet | 177.405 | 208.250 | 16.00 | 150/150 | PASS scope only |
| fcl | 3809.054 | 3870.243 | 57.71 | 150/150 | FAIL |

Bullet Solver CPU 66.69% reduction, sampled contact count 47.62% reduction. ODE support chain tray→dish00→dish01→dish02 (9/8/8 points typical), Bullet 4/4/4. This is DART CollisionResult direct evidence, not inference from direct tray ECM. Max penetration ODE ~0.024μm, Bullet 9.43μm, FCL36.58mm. Bullet max XY0.546mm, tilt0.00572rad; FCL upper dish tilt0.145rad exceeds isolated 0.1rad screen. FCL rejected. Screen thresholds are not replacements for product gate; contact sampling does not prove every physics step. Collision detector affects contact manifold and dynamics; no product promotion, no new safety or physical waiver.

Next: opt-in Bullet diagnostic only, retain DART solver and all control/sensor/geometry contracts. Full GUI actual product route and independent raw STOP/transfer/physical/RTF comparison against existing ODE archive. No repeated ODE full route unless comparability fails. Default ODE unchanged. Formal physical and raw transport HOLD retained. No paid AI calls.

Reference: https://gazebosim.org/api/sim/8/physics.html

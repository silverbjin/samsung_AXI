# RTF80 R00~R02 — 실행 프로파일 감사 및 최소 검수 계획

실제 P02/429, P05/432 생성 Nav2 YAML MPPI 1500, scan 기반 local costmap, Odom bridge publisher_queue 64. P05 probe manifest Bullet / mask 12-15, generated SDF step .001, tray 640x480 triggered true, 전방 RGB sensor 없음. Bridge에 front RGBD topic 선언은 잔존하므로 활성 전송 여부 미확정. Passive RViz 10FPS manifest 확인. 기존 ledger flags.mppi_batch 2000을 1500으로 수정(실행 코드 변경 없음). 현재 runtime은 CI 9655d72와 비교 docs/reports 이외 diff 0. P05는 pre-goal RED라 전체 mission UI/실제 카메라 동작 재확인 아님.

R01: 기존 별도 stationary 검수는 P05/D06 전체 구성과 다르므로 중복 실행 대신 동일 P05의 실제 pre-arm 및 pre-goal gate를 활용. runtime.preflight/graph/STOP/startup_ready, arm_verified, freshness 및 CM gate 유지. standalone no-goal 검수를 한 것으로 주장하지 않음. 실패하면 Goal 차단 및 RED 보존. D07 RELIABLE 후보 기각 유지. 추가 full route 시도는 한 회 한정. P02/429 원본 및 P05 CI/Owner affinity component 재사용. 성공 후 엄격한 route/config/physical/DDS 비교, 불일치 시 HOLD. 새 소스·CI·유료 자원 없음.

Exact release 3cf3f1973b8e024fc33b1431d1b5111b916e1e4a, run 20261206T082000Z-433. 기존 history와 모든 D07 보고서 보존. 원본 검수 후에만 성능 판정.

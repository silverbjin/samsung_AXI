# ARCH-G00 — 실제 원격 AS-IS 감사 (2026-11-30)
상태: SOURCE_AUDIT_PARTIAL / RELEASE_HOLD. 기존 기능 및 안전 정책 변경 없음.
## WHAT / WHY
main 1d7bbf244143aeb8a9b6c71f9c2605d53ac38b4b, E ce5c5b2b9cd7f17a8bb5601bce4a531c829b0b8b 직접 조회. PR #44 merged cc66b66a16ffc8020498d973ebe31a5c4ca439e0, PR #66 OPEN draft. 신규 브랜치는 E HEAD에서 생성. Legacy Owner PIN efedaf38aca421bcdd3056584483b9a85f00ba8b, seed 57c5f57b471a92ae11adf1d2432d44aa8640d2ad, synthetic L2 d2ec6f8b89f7bc423724bec13de9b3aa6a536cea, Owner RED 4a32ac019406a2b496efc5b386e9e79c3a76aa65 보존. main merge 금지.
## AS-IS 및 변경 영향
| 경계 | Legacy efedaf38 | Product 4a32ac0 | 영향 |
|---|---|---|---|
| 제어 | navigation_adapter.py:60-214 BasicNavigator, 이동 >=.05m/2 samples | product_runtime.py:19-231, product_navigation.py NavigationBoundary exact accepted UUID, late accept cancel, terminal/postterminal dwell, arrival >.25m/3 samples/AMCL <=.8m | Product 재사용 후보 |
| 관측 | smartdish_e_wsl2_one_shot.sh:154 이후 별도 smartdish_e_live_witness.py | smartdish_e_product_session.py:250-339 동일 node Witness, DDS log, runtime.step 및 sample 직렬 | CPU/IO 및 예외 결합 |
| 지도 | S2 map03, prepare_nav2_params.py | A04 clearance + scan-plane localization, pin b73920d77e7e40577958b672dbf6a6fcc5e3bb1bcaeb4b018663bc5d101ef87a / 67b40b1cbdb2eba004c8374676bb3f9cfb255d88b9be3809cd5c5f2cb8f7fc21 | 동일 모드 실험에서 제품 구성 동결 |
| Nav2 | 원본 overlay | A04 moving_params: AMCL alpha .015, min particles 1000/max 3000, beam120, vx .20/wz .60, cost footprint true, smoother limits | 구성 비교 필요 |
| 물리 | S7 RGBD overlay | instrument: contact sensors 50Hz, ECM plugin, product tray/dishes, LOAD/UNLOAD | 유지, generated SHA 추가 감사 |
| D/C | legacy FSM, no C | recovery transport + actual CPU subprocess or double, capture + staff | mode 분기만 허용 |
| B | legacy witness receipt | B product independent replay + E adapter | per-session strict 유지 |
비교 API efedaf38...4a32ac0: ahead 287 behind 0, 파일 응답 300개 제한; 전체 diff라고 주장하지 않음.
```mermaid
flowchart LR
D0[Legacy D] --> A0[BasicNavigator] --> N0[Nav2 CM Gazebo]
N0 -. DDS .-> W0[독립 witness process]
W0 --> Q0[검수]
D1[Product D] --> E[Product Session]
E --> A1[ProductRuntime]
A1 --> N1[Nav2 CM Gazebo]
N1 -. Pose TF contacts .-> W1[동일 node Witness]
W1 -->|sample exception| E
E -->|abort| A1
W1 --> B[Archive B QA]
```
## EVIDENCE / ROOT CAUSE
Owner 보고서 E_PROD_08_OWNER_SYNTHETIC_20261130_TF_QUEUE_RED_EDU_KO.md 및 원장: accepted 후 2.225s, raw pose age65.669ms, Odom31.926ms, Scan172.869ms, oldest queued504.816ms, 5/32, transport/DDS21/21. PoseWindow.guard_age .5s; Witness.sample -> exact map/base TF -> _sample geometry; session:339 및 389~421 예외 -> D fail, exact cancel, terminal/post-stop. 특정 TF edge, CPU/AI 인과 미확정. RViz exit -6/Gazebo segfault 별도 종료 RED. 원본 Owner archive 미확보; 이전 보고서 기록 SHA 59cff1a72da8893ea171266d6cb6a1c700a217d1ed9a125e58371a2719e84ae3만 인용.
## 실제 GitHub CI job/artifact metadata 재조회
| Run | actual result | Artifact ID / GitHub ZIP digest |
|---|---|---|
| 46348091315 | actual-synthetic + independent-qa success | 15345378653 55df964b31155cc554856530b3b903e3c39860cfd608ab4b3e6e6f48b20e7aea; 15344814347 5d9578ecfc8dc95477f215c09c3451ab83d24f4f981e578891a39147b4759d60 |
| 46348091290 | three single-world success, QA1/2 success QA3 failure, gate skipped | 15346395100 d42e932d74c78aa0fc49dd90d5cb6e47c6cc865e80b94a1eb4268367b24063af |
| 46351861557 | support-replay success | 15346257944 d8387b43cea02a08181f3562810d5346a5d7288c38f73437dbd63af422fa7cd2 |
| 46355474960 | forensic success, historical strict RED/HOLD not qualification | 15348546258 d03670c3cd66db9283be0458736601dd559eb7959c539e042c8ea48a2447a5c9 |
GitHub metadata digest는 직접 ZIP bytes hash 재계산이 아님. 기존 원장 inner index 결과와 구분. 직접 raw artifact audit, generated world/SDF/map/runtime manifest 비교 남음. 사용자의 원본/private 가중치 공개 금지.
## TEST / RESULT / LIMITATION / LESSON
공통 계약과 A~E 명세(49b6e802), 범위 명세 및 연구 원장, 기존 final acceptance 및 실패 보고서, 주요 source를 실제 fetch. source-level 비교 확정, G00 전체 완료 아님. 필수 guard와 증거 조건의 추적성은 설계 표 참조. 새로운 L0/L1/L2/L3 미실행. 기존 safety guard 비활성 금지. 오래된 join timestamp와 최신 상태 freshness는 다른 predicate이나, 기존 join이 registration/clearance/tilt/dish/velocity 검사를 가로막으므로 단순 catch/continue 금지.

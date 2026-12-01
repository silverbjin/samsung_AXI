# ARCH G02-05-03 / G02-05-04 — DBG02 GREEN 및 결함 전달 회귀 검수

## 고정 증거
- 실제 통합 PIN: `66ef7a8ac476c2e5edad86d7403ec99f7432b95d`, [Run 46380538535](https://github.com/silverbjin/samsung_AXI/actions/runs/46380538535). 실제 mission 및 independent QA 두 job SUCCESS. 원본 ZIP 15359310763, QA ZIP 15359001857 SHA-256 직접 대조; TAR SHA-256 `00e3f67dad223acde1a12dc309950224b8a8ac4bb73d5c5ba8540b02e6f9cd27`, 내부 140/140 및 파일 개수 일치.
- B `E_INDEPENDENT_CI_SYNTHETIC_PHYSICAL_QA_PASS`, Shadow `OBSERVATION_INTEGRITY_PASS`, Safety `NOMINAL_SHADOW_COMPARISON_PASS`. 원본 /collection/request 1건, 전체 483621건, safety history 8369건/active 7401건, heartbeat 3701건, active fault 0, identity events 9. 기존 live guard UNCHANGED; motion_authorization NONE. 이전 RED 기록 유지.

| leg | UUID | independent raw stop dwell s | active samples | max Odom age s | min clearance m |
|---|---|---:|---:|---:|---:|
| TO_TABLE | df65a32732654f0b9d5514c40fb8bb17 | 1.312665950 | 1760 | .166673 | .297125 |
| TO_RETURN | dc0f5d7e5d9c49bd92a8d3ae8603cccb | 1.335248811 | 3494 | .171739 | .396547 |
| TO_HOME | 4b011f2bfd834b0c8fa3a60b0dfaaf2c | 1.319409325 | 2147 | .182686 | .367161 |

## G02-05-04 집중 검수
- 실제 ROS Action fixture PIN a55759e2cf1c4f038fb3dd025ad1a165b8031716, Run 46381304853, ZIP 15358029319 SHA-256 대조. 정상 SUCCEEDED; heartbeat expiry, candidate ODOM_FRESHNESS, wrong UUID 세 케이스 CANCELED; 정확 UUID 및 27개 Odom sample씩 1.300012678/1.300258648/1.300138689/1.300179488초 연속 정지 검증. velocity publisher 0. **Fixture, 실제 Gazebo 아님.**
- 신규 sticky fault PIN 92d9b2f0908aa94257b026c7052e6dc8d396c054, Run 46381764890 ZIP 15359145467: 기존 RED history seq 6961 누락 재현, 즉시 heartbeat 및 후속 19개 heartbeat sticky 유지 replay PASS. Run 46381764724 ZIP 15358139648 IPC/reviewer/recorder/resource regression PASS. ZIP 해시 직접 대조. **기존 원본 replay이며 신규 process 실제 장애 전송의 증명은 아님.**

## 판정과 다음 단계
G02-05-03 정상 accepted-to-stop 통합 GREEN. G02-05-04는 후보/fixture 및 역사 replay GREEN. 신규 실제 child의 순간 결함 전달, 실제 Gazebo additive cancel/stop, pre-accept safety, recorder failure isolation, authority switch 모두 미입증. G03 이후 NOT_RUN, Owner L3 NOT_RUN, main merge HOLD. 현재 GREEN은 synthetic 모델 CI이며 private 모델 정확도 PASS 아님. 임계값, timeout, 기존 제어, 사용자 PC 환경 변경 없음. 다음은 실제 child DDS/IPC 집중 음성 사례이며 전체 nominal 반복부터 시작하지 않음.

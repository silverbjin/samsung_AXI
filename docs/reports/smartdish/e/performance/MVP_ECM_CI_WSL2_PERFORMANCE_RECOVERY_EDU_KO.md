# SmartDish MVP ECM의 CI·WSL2 성능 차이 조사

## 판정

ECM OFF는 CI와 WSL2 모두에서 상세 Observer의 두 TSV를 제거했습니다. 같은 Goal UUID 구간에서 WSL2 DDS RTF와 Gazebo Native RTF가 최대 0.0044%p 차이로 일치했습니다. 계측 방식은 개선 방향 차이를 설명하지 못합니다. WSL2에서 OFF의 전체 관측 CPU는 실제 시간당 거의 일정했고, 시뮬레이션 시간당 비용은 높아졌습니다. 이 증가분에는 느려진 시뮬레이션의 분모 효과가 포함됩니다.

## ECM-R00 원본

| 원본 | Source SHA | 실행 ID | Archive SHA256 |
|---|---|---|---|
| CI ON | 5ce403f99daf6afc60e4ee18777ee064527b5a2b | [47261093066](https://github.com/silverbjin/samsung_AXI/actions/runs/47261093066) | 832875c89bfa98c8a5cb38140eaf32e3796431f4102ad386f5caaf52d532c315 |
| CI OFF | 863892095413f517ef2786708d69fbe2fe6ea7a1 | [47263276014](https://github.com/silverbjin/samsung_AXI/actions/runs/47263276014) | df9cbf683796e2ddaeddbe6d05e3594c35c9cfd9fd6f65deb18d64ad68e07d28 |
| WSL2 ON | 846eb0055fb16d8eaebd6cbc913592fc24774e1e | 20261204T064200Z-306005 · job_9fc7b9503345 | 5abc7cde0e0c634e89afe5740375e0e322e70379578e68a6f4bf2ff0913a2c20 |
| WSL2 OFF | 같은 PIN | 20261204T064200Z-306006 · job_6644cd4c3f03 | f77b0cadf43af24488e41d22a927ec0c3fcb54fb291f7a62ca2bd4b0ca37c194 |

CI Artifact 15806752838, 15807613803의 ZIP SHA256은 각각 `405e5a099a39fc07a6127cdebea82af82c1d9c2125e438eabb5065467edf80b9`, `a92f9ce8a269f3d3a4fbc156ba335478616d8a1bf1dfe5afaff0ec2611a4a690`입니다. ZIP CRC와 네 Archive의 내부 SHA256SUMS 전체를 확인했습니다. WSL2 arm review 해시는 각각 `b01a306880730744d11f70347a07cb70f29e6709694abe29284f87ed53b0f680`, `abf46f6776ddf569b95f0e6b5b838be7257871c5267dab470bb1c7a39183725d`입니다. 기존 A_ON 독립 B Receipt `dcd0d6bf5b2a04dfbe25fbc0089acf818e9c2e851593b43c4bd10708e1003233`의 178,331 step과 68,125/68,125 적재 지지를 재사용합니다.

## ECM-R01 실제 실행 구조

```mermaid
flowchart TD
    G["Gazebo Server · llvmpipe"] --> B["ROS-Gazebo Bridge"]
    G --> E["Observer 상세 TSV · Pose Transport"]
    B --> O["Python Product Session · 실시간 Guard"]
    O --> N["Nav2 · Collision Monitor"]
    B --> D["CI DDS /clock · 센서 수신기"]
```

```mermaid
flowchart TD
    G["Gazebo Server · Ogre2"] --> Q["Gazebo GUI · WSLg D3D12"]
    G --> E["Observer 상세 TSV · Pose Transport"]
    G --> B["ROS-Gazebo Bridge"]
    Q --> P["Native Stats · Thread/GPU Probe"]
    G --> P
    B --> O["Owner Runtime · 실시간 Guard"]
    O --> N["Nav2 · Collision Monitor"]
    B --> S["Safety Shadow · Native Contact Projection"]
    B --> R["Native Recorder · Raw Spool"]
    B --> V["Passive RViz 10 FPS"]
```

Native Recorder와 Safety Shadow는 Bridge 발행을 각자 구독합니다.

| 항목 | CI ON/OFF | WSL2 ON/OFF |
|---|---|---|
| Observer | ON c78a6985…, OFF de796421…. ON 기본값, OFF 명시 false | 양쪽 de796421…, CI OFF와 바이너리 해시 일치 |
| 빌드 | GNU 13.3.0. CMake 호출에서 Build Type 미지정 | A GNU 13.3.0, B 캐시 재사용. 실제 캐시 최적화 플래그 미계측 |
| Physics | Physics, Contact, Ogre2 플러그인 | 같은 종류의 플러그인, 1 ms/step 관측. Solver 함수 비용 미계측 |
| Renderer/Host | 4개 CPU affinity, llvmpipe 2 threads, GUI·RViz 없음 | Gazebo 두 launch branch, RTX 3060 D3D12, RViz 10 FPS. 현재 WSL2 읽기 검사에서 16 CPU |
| Sensor/Bridge | 정적 Contact 28개, 설정 50 Hz. Bridge 46항목. RGB 트레이 트리거 0·수신 0 | 같은 Bridge 해시와 카메라 관측. 실제 DDS Contact 처리량은 아래 참조 |
| Pose | 로봇 Pose Publisher 20 Hz, 별도 Observer 콜백 유지 | 동일 Pose Publisher, 적재 중 로봇과 식기 3개의 Pose 수신 |
| Runtime | 실시간 Guard, CI clock witness. Archive에 architecture_shadow 없음. 성능 manifest ON ACCEPT, OFF DEV | 양쪽 DEV. 실시간 Guard와 Python Safety Shadow, Native Contact 및 Native Recorder 활성화. TF 사후 분석과 Native/GPU 프로브 |
| Nav2·DDS·Storage | 생성 YAML MPPI 2000, Controller 20 Hz. 컨테이너 /work, DDS Clock | 같은 생성 YAML. 배치 live readback 미보존. Linux 홈 경로, Recorder manifest에 DDS QoS. 실제 Discovery 설정과 디스크 I/O 미계측 |

CI workflow는 ECM screen 변수만 추가하며 CI 컨테이너 실행기의 환경 전달 목록에 Architecture Live/Safety Shadow가 없습니다. WSL2 Owner launcher는 두 플래그를 명시적으로 활성화했습니다. 실동작은 Archive의 process tree, Native Spool, Safety/Contact Receipt로 확인했습니다.

네 실행 모두 gz-sim vendor 0.0.13, gz-physics vendor 0.0.10, Nav2 MPPI 1.3.14, ros-gz-bridge 1.0.25, Fast DDS RMW 패키지 8.4.5의 정확한 패키지 리비전이 일치했습니다. 실제 Fast DDS 스레드 이름은 WSL2 원본에서 확인했습니다. CI의 사용 중인 RMW 런타임과 Physics 백엔드 이름은 원본으로 확인하지 못했습니다.

## ECM-R02 프로세스별 비용

Goal Accept에서 같은 UUID의 Terminal까지 완전히 포함되는 샘플을 사용했습니다. PID와 시작 tick을 같이 비교해 자기 user/system tick을 차분했습니다. 자식 누적 tick은 합산하지 않습니다. launch.log의 서버·GUI 명령과 PPID로 Ruby 프로세스를 분리했고 processes.json에서 Recorder·Safety PID를 찾았습니다.

| CPU-s / Sim-s | TO_TABLE ON→OFF | TO_RETURN ON→OFF | TO_HOME ON→OFF · HOLD |
|---|---:|---:|---:|
| Gazebo Server | 2.622 → 2.565 | 4.560 → 4.761 | 2.495 → 2.711 |
| Gazebo GUI | 1.653 → 1.746 | 2.799 → 3.159 | 1.523 → 1.836 |
| Owner Runtime | 2.351 → 2.433 | 3.880 → 4.228 | 2.173 → 2.556 |
| Safety Shadow + Native Contact | 2.086 → 2.150 | 3.404 → 3.710 | 1.928 → 2.271 |
| Native Recorder | 0.818 → 0.841 | 1.188 → 1.271 | 0.753 → 0.878 |
| ROS-Gazebo Bridge | 1.061 → 1.094 | 1.361 → 1.460 | 1.000 → 1.145 |
| Nav2 Controller | 1.011 → 1.085 | 1.485 → 1.739 | 0.896 → 1.117 |
| RViz | 0.661 → 0.695 | 1.025 → 1.161 | 0.622 → 0.782 |
| 기타 관측 프로세스 | 7.192 → 7.545 | 10.058 → 11.121 | 6.530 → 7.977 |
| 합계 | 19.456 → 20.152 | 29.760 → 32.610 | 17.921 → 21.274 |

1 ms step이라 위 값은 µs/step으로도 읽을 수 있습니다. 관측 시간 커버리지 TO_TABLE 98.70%/95.98%, TO_RETURN 98.81%/98.81%입니다. 현실 시간당 전체 CPU-s는 TO_TABLE 9.952→9.967, TO_RETURN 9.240→9.244입니다. TO_RETURN Server는 307.37→308.42 CPU-s, 현실 시간당 1.416→1.349입니다. GUI는 188.67→204.66 CPU-s 및 0.869→0.895 CPU-s/Wall-s, Controller는 100.08→112.66 및 0.461→0.493입니다. 프로세스 증가의 Critical Path 귀속은 HOLD입니다.

TO_RETURN 스레드별 CPU-s/Wall-s는 Gazebo Server 주 스레드 0.765→0.769, GUI gz::gui::plugin 0.405→0.416, QSGRenderThread 0.249→0.256, Owner 주 스레드 0.616→0.595, Safety 주 스레드 0.967→0.968입니다. GPU 장치 전체 중앙값은 36%→34%입니다. 프로세스별 GPU, context switch, runnable 대기, Native Contact 함수 단독 비용 및 디스크 실제 쓰기는 NOT_MEASURED입니다. CI Resource 원본은 cgroup·CPU pressure 기록이며 같은 PID/스레드 분석은 NOT_MEASURED입니다.

TO_RETURN의 Recorder 수신은 Contact 615→560건/Wall-s 및 2,002→2,001건/Sim-s, Pose 24.6→22.4건/Wall-s 및 약 80건/Sim-s, 전체 995→908건/Wall-s입니다. 이 원본에서 OFF가 수신량을 늘려 개선을 상쇄했다는 가설은 기각합니다. Contact CDR은 약 1.064→1.001 MB/Wall-s였습니다. Spool 전체 504,215→465,506건, 큐 최대 19→183건, Recorder drop 0→0입니다. 큐 최대치는 지연 분포나 디스크 대기를 측정하지 않습니다.

TO_RETURN 호스트 PSI의 CPU some 대기 시간 비율은 18.39%→19.39%, I/O some은 0.020%→0.026%였습니다. CPU cgroup quota 제한과 throttling은 관측되지 않았습니다. PSI는 호스트 수준이며 특정 Gazebo 스레드의 runnable 대기를 보여주지 않습니다. [구간별 CPU·시계·토픽 수치](evidence/mvp_ecm_recovery/original_archive_cpu_clock_review.json)

## ECM-R03 같은 구간의 시계 비교

CI는 stress/clock.jsonl을 재계산했습니다. WSL2는 기존 smartdish_e_rtf80_spool.records로 각 CDR SHA256과 sequence를 검증한 뒤 DDS Clock의 초·나노초를 해독했습니다. 경계는 raw_stop/nav_events.jsonl의 Goal UUID를 사용했습니다.

| 구간 | CI DDS ON→OFF | WSL2 Native ON→OFF | WSL2 DDS ON→OFF | WSL2 Native 통계 필드 단순 평균 |
|---|---:|---:|---:|---:|
| TO_TABLE | 68.3882% → 83.8926% | 50.5462% → 47.5162% | 50.5478% → 47.5138% | 50.9163% → 50.3657% |
| TO_RETURN | 52.3388% → 60.4410% | 30.7054% → 28.0140% | 30.7068% → 28.0156% | 31.0958% → 28.7332% |
| TO_HOME | 66.9689% → 82.9576% · HOLD | 54.8005% → 45.9593% · HOLD | 54.8041% → 45.9609% · HOLD | 55.8371% → 48.4873% |
| ALL_ACTIVE | 61.1506% → 72.4328% · 참고 | 41.6902% → 37.1985% · HOLD | 41.6946% → 37.1998% · HOLD | 42.3353% → 38.8515% |

Native real/Steady 경과 시간 비율은 양쪽 모든 구간에서 0.99999982~1.00000201입니다. ALL_ACTIVE는 첫 Accept부터 마지막 Terminal까지 연속 구간으로 중간 LOAD/UNLOAD를 포함합니다. 세 주행 구간 차분값 합산 RTF는 Native 41.4608%→36.8512%, DDS 41.4639%→36.8539%입니다. CI TO_HOME 길이 편차 6.38%, WSL2 TO_HOME 종료 위치 0.1203 m 및 길이 7.52% 편차를 유지합니다. 두 WSL2 실행의 E_LAUNCH_CHILD_EXIT_UNPROVEN은 주행 뒤 종료 RED입니다.

## ECM-R04 Observer 함수 비용

PostUpdate의 OFF 분기 아래에는 Model·Name·Pose 순회, worldPose, Collision·ContactSensorData 순회, ContactPairs add/finish, identity/tick TSV 직렬화·출력 및 flush가 있습니다. ObserveTransport의 Pose TSV는 별도 콜백입니다. Gazebo Physics Solver와 Contact System은 Observer 바깥에서 실행됩니다.

기존 P4의 TSV 변환 절감량은 약 0.258초/66,934행이므로 포맷부터 바꿀 근거가 부족했습니다. 함수 계측은 CMake 및 SDF 두 opt-in을 요구합니다. 호출을 누적하고 127 step 간격의 wall/thread CPU 및 명시적 flush 시간을 측정합니다. 4,096 step마다 누적치를 저장합니다. 중첩 구간은 합산할 수 없고 iostream 직렬화는 버퍼 삽입과 같은 항목입니다.

검수 범위는 기존 A_ON World·로봇·동적 식기 3개를 이용하는 WSL2 정지 Gazebo 서버입니다. ON 원래 바이너리, ON 계측 빌드, OFF 계측 빌드를 한 차례만 비교합니다. R05 이후 적용 여부는 이 결과와 기존 제품 실행치의 범위를 각각 고려해 판정합니다.

### WSL2 실제 정지 계측

| Arm | Native RTF | 실측 범위 | 종료 |
|---|---:|---|---|
| ON_BASE 원래 바이너리 | 89.5640% | 8,100/8,100 정지 적재 지지 | 첫 종료 증명 HOLD |
| ON_METERED | 90.7623% | 8,123/8,123 정지 적재 지지, 상세 계측 8,192 step | Server -11 RED |
| OFF_METERED | 91.5483% | 같은 바이너리, 상세 계측 8,192 step에서 상세 처리 0회 | Server -11 RED |

| 진단 함수 구간 | ON 호출 · 측정 표본 | 표본당 thread CPU | OFF 호출 |
|---|---:|---:|---:|
| 상세 PostUpdate 전체 | 8,192 · 64 | 50.080 µs | 0 |
| Model·Name·Pose 순회 | 8,192 · 64 | 16.415 µs | 0 |
| worldPose | 32,768 · 256 | 0.659 µs | 0 |
| Collision·ContactSensorData 순회 | 8,192 · 64 | 13.870 µs | 0 |
| Contact Pair 분류·검증 | 40,960 · 320 | 1.304 µs | 0 |
| Contact Pair 정렬·중복 제거 | 8,192 · 64 | 1.747 µs | 0 |
| Tick TSV 포맷과 스트림 | 8,192 · 64 | 15.504 µs | 0 |
| 명시적 flush | 82 · 82 | 3.131 µs | 0 |

빈 타이머 평균은 ON 0.472 µs, OFF 0.351 µs입니다. ON 계측/원래 바이너리 RTF 차이는 +1.1982%p였으며 같은 조건의 반복 분산이 없으므로 오버헤드 상한을 결정할 수 없습니다. 같은 계측 빌드에서 OFF 차이는 +0.7861%p로 제품 선별 기준 +3%p 미만입니다. Solver 함수 비용은 별도 직접 계측이 필요합니다. 정지 계측의 50.080 µs/step을 과거 TO_RETURN 67,400 step에 대입하면 약 3.38 CPU-s입니다. 이를 전부 원래 219.505초 구간의 Wall Time 감소로 가정해도 약 +0.48%p인 규모입니다. 정지 함수 비용을 이동에 대입한 참고치입니다.

ON_BASE job_f81579822e7f, Source ff63e495fea583c8211f3a2e46b08cebf1066225, 실패 Receipt SHA256 42204935c53b373bdaad1b009e57467d3b6b8ea4bc61cc92c6b6d6018d6d94b6, 회수한 Native stats SHA256 367237edc27968d95ca332c89dbfd5a4f60dad523fea1fa161c44c43ed61db46입니다. 나머지 두 arm은 job_52773b2a7e10, Source c855755b772aa3d1189743d532ccd0ab8b78e18d, Receipt SHA256 b9e432ca71d9816e77c0142dc24b861dec0d134abccacb44adcb830d8c9aa923입니다. 동일 계측 Observer SHA256 982f0a43d832d17f10cb740d18d8a3ae54f419f1fff8e65bf23d9b25a16a0079입니다.

## ECM-R05 환경 분리

DDS 수신량 증가와 시계 차이 가설을 기존 제품 원본에서 기각했습니다. R04의 헤드리스 정지 후보를 재사용하고 같은 SDF·측정 범위에 별도 Gazebo GUI만 추가해 검수했습니다. 각 검수의 8초 시뮬레이션 창 전부터 QSGRenderThread가 실행되었습니다. GUI 설정 SHA256을 같게 유지했고 원본 설정 해시를 다시 확인했습니다.

| 실제 WSL2 범위 | ECM ON | ECM OFF | OFF−ON |
|---|---:|---:|---:|
| 정지 헤드리스 · 같은 계측 바이너리 | 90.7623% | 91.5483% | +0.7861%p |
| 정지 Gazebo GUI · 같은 계측 바이너리 | 85.6725% | 87.7308% | +2.0583%p |
| 기존 통합 주행 TO_TABLE | 50.5462% | 47.5162% | −3.0300%p |
| 기존 통합 주행 TO_RETURN | 30.7054% | 28.0140% | −2.6914%p |

GUI를 추가한 정지 조건에서 RTF는 ON 5.09%p, OFF 3.82%p 낮아졌습니다. 이 조건에서 OFF 개선 방향은 유지되었으므로 GUI 추가만으로 기존 제품의 역전이 재현된다는 가설은 지지되지 않았습니다. GUI 조건의 ON 상세 PostUpdate는 57.59µs/표본, OFF는 0회였습니다. 단일 순차 비교이며 실행 순서와 배경 변동이 남아 있습니다. 제품 TO_RETURN의 Native time 차분을 iteration으로 나누면 3.257→3.570 ms/step입니다. 정지 Observer 비용 절감과 주행 Critical Path 차이를 직접 등치할 수 없습니다.

GUI 검수 job_cf86b64cd0af, Source ec4d965929e09fc392e7008458305ca696bbc37d, Receipt SHA256 380b918149f8279704c4181c13eeab668c7407d3a25de3aa680449a0d0f455ec입니다. GUI 두 arm exit 0, Server 두 arm exit −11 RED였습니다. 정지 ON은 8,103/8,103 step 적재 지지를 확인했습니다. Native/Steady 시간 비율은 정지 비교 전체에서 0.999994~1.000050입니다. 실제 계측 원본과 파일별 SHA는 Receipt에 보존했습니다. [정지 GUI 실측 Receipt](evidence/mvp_ecm_recovery/r05_gui_stationary_receipt.json)

## ECM-R06~R08 적용 판정 및 I2 재개

| 개선 자산 | 소스·브랜치 | 실행 프로파일 | 실제 검증 |
|---|---|---|---|
| 기존 ECM 상세 OFF | 기존 구현 계승 | 기존 명시 진단 프로파일에서 활성 | 실제 WSL2 정지 비용 제거 확인. 기존 통합 주행 RTF 개선 미재현 |
| 함수별 타이머 | 진단 코드 커밋·실제 WSL2 빌드 | 별도 정지 Fixture에서만 CMake/SDF opt-in | 헤드리스·GUI 두 쌍 실측. 기존 종료 RED 유지 |
| 추가 제품 최적화 | R06 보류 | R08 배포 승격 보류 | R07 신규 제품 주행 NOT_RUN |
| I2 MPPI 1500 | 기존 구현 계승, A_ON 원본으로 오프라인 설정 사전검증 | Candidate Admission 재개 | 라이브 파라미터, 실제 주행 RTF 및 후보 안전·물리 검수 대기 |

ECM 상세 Observer CPU 절감은 입증되었습니다. 관측된 CI +11.28%p를 WSL2 통합 주행에서 ECM 단독 변경으로 재현할 근거는 확보되지 않았습니다. 시계 차이, OFF에 따른 DDS 수신률 증가, 정지에서 GUI만 추가하는 세 원인 가설을 대조했습니다. 통합 주행의 역전 원인은 여전히 OPEN입니다. 실제 WSL2 정지 GUI에서 +2.06%p를 관측했으나 +3%p 선별 기준에 못 미쳤고 반복 분산도 확인되지 않아 제품 최적화 후보 승격을 보류합니다. 동일 CI 및 전체 주행 A/B를 반복하지 않았습니다.

QA_FULL의 독립 물리 증거와 MVP_LIGHT_INTEGRATED의 기존 운영 계약을 보존합니다. 다음 활성 단위는 I2 Candidate Admission입니다. 기존 A_ON Archive의 YAML과 생성 BT 해시를 확인한 뒤 기존 어댑터로 MPPI 2000→1500 한 항목만 달라짐을 검증했습니다. 기준군의 실제 ROS 파라미터 readback과 후보 Admission은 대기 상태입니다. I2 실제 검수 후 I3→I4→I5→I6→G07 순서를 유지합니다. SentinelX job·원본·Receipt를 연결했으며 Level 5의 종료 이벤트 자동 재개는 이 사이클에서 별도 검증되지 않았습니다. [I2 오프라인 설정 증거](evidence/mvp_ecm_recovery/i2_original_config_preflight.json)

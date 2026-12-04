# SmartDish E 통합 주행 ECM 성능 역전 조사

## 판정과 첫 검수

**TO_RETURN은 첫 시뮬레이션 1초부터 ECM OFF의 스텝 진행이 느렸고, 같은 경로를 10등분한 모든 구간에서 차이가 관측됐습니다.** OFF는 2,618개 적은 스텝으로도 실제 시간이 11.744초 더 걸렸습니다. 경로 진행률별 실제 시간 차이를 분해하면 스텝 진행 단가 증가가 **+20.645초**, 시뮬레이션 시간 감소가 **−8.901초**였습니다. TO_TABLE은 초반 부호가 섞였고 40% 이후 모든 구간에서 OFF가 느렸습니다.

**Gazebo Server 주 스레드의 CPU 실행과 런큐 대기를 우선 분리할 필요가 있습니다.** TO_RETURN의 주 스레드 CPU 사용은 관측 Wall-s당 0.765→0.769 CPU-s였고, Native Step당 약 2,456→2,712 CPU-µs였습니다. GUI와 Controller의 Wall-s당 CPU 사용도 늘었습니다. 함수별 비용, 스케줄러의 runnable 대기, GPU나 I/O 차단은 원본으로 구별할 수 없습니다. A_ON이 먼저 실행된 단일 쌍이므로 순서와 호스트 상태의 영향도 남습니다. 첫 검수는 **동일 계측의 B_OFF→A_ON 역순 한 쌍**을 제안합니다.

| 범위 | ECM ON | ECM OFF | OFF−ON |
|---|---:|---:|---:|
| CI TO_RETURN DDS | 52.34% | 60.44% | +8.10%p |
| WSL2 통합 TO_TABLE Native | 50.55% | 47.52% | −3.03%p |
| WSL2 통합 TO_RETURN Native | 30.71% | 28.01% | −2.69%p |
| WSL2 정지 GUI · Server D3D12 | 82.96% | 84.41% | +1.45%p |
| WSL2 정지 GUI · Server llvmpipe | 79.58% | 83.14% | +3.56%p |

CI는 llvmpipe, 4개 CPU affinity, GUI·RViz 미사용이며 통합 실행의 Owner 측 Architecture Shadow 구성이 없었습니다. 통합 원본 양쪽의 실행 전 GLX 검사는 RTX 3060 D3D12입니다. 통합 원본에는 Server·GUI별 GL_RENDERER가 없으며, PID별 렌더러가 확인된 정지 교차 검수는 주행 중 GPU 동기화 비용을 포함하지 않습니다. [CI·WSL2 원본 감사](MVP_ECM_CI_WSL2_PERFORMANCE_RECOVERY_EDU_KO.md) · [정지 GPU 교차 검수](MVP_WSL2_GPU_ECM_CAUSAL_REVIEW_EDU_KO.md)

## 원본 재검증과 구간 결과

- 두 Archive SHA256과 사용 파일의 내부 SHA256을 재검증했습니다. 실행 PIN, Observer 바이너리, 로봇·Bridge·지도, 정규화 World·Nav2 YAML, 패키지·호스트·렌더러, 실행 정책 및 RViz FPS의 13개 정규화 Fingerprint가 일치합니다. A_ON에 상세 TSV 두 개가 있고 B_OFF에 없으며 Pose Transport는 유지됐습니다. 같은 PIN의 Observer PostUpdate는 OFF일 때 Model·Pose·Contact 순회와 상세 기록 전에 반환합니다. 주행 중 Observer와 Physics Solver의 개별 CPU 시간은 미계측입니다. [Observer 소스](https://github.com/silverbjin/samsung_AXI/blob/846eb0055fb16d8eaebd6cbc913592fc24774e1e/scripts/smartdish_a04_observer/Observer.cc#L86)
- 양쪽 모두 AI OFF와 MVP_LIGHT_INTEGRATED를 기록했습니다. 생성 YAML의 MPPI batch_size 2000과 라이브 BT 경로·Controller 안전 파라미터를 재검증했습니다. MPPI batch의 라이브 readback은 미보존입니다. Gazebo GUI, Passive RViz 10 FPS, Native Contact·Recorder, Safety Shadow, TF 및 원본 Odom 소비 경계를 확인했습니다. 카메라 수신 프레임·트리거는 양쪽 0건입니다. TO_RETURN의 LOAD와 UNLOAD는 같은 적재 ID 158·163·168로 성공했습니다. 양쪽 세 Goal과 독립 STOP 재생이 성공했으며 Launch 종료는 공통 RED E_LAUNCH_CHILD_EXIT_UNPROVEN입니다. [기존 I1-E pair와 STOP 증거](evidence/mvp_i1_e_20261204T064200Z-306006/pair.json)

| 구간·arm | Goal UUID | Sim-s | Native Real-s | Steady-s¹ | Iteration | Native RTF | Server 주 스레드 CPU-s/관측 Wall-s |
|---|---|---:|---:|---:|---:|---:|---:|
| TO_TABLE ON | a2a2f71f52a14026b4a4d3b630635271 | 42.560 | 84.200 | 84.200 | 42,560 | 50.5462% | 0.625 |
| TO_TABLE OFF | b1da112fd31f40698f7178b06672e2eb | 42.482 | 89.405 | 89.405 | 42,482 | 47.5162% | 0.623 |
| TO_RETURN ON | 899020cc683a4c61a204b9de8b29ae53 | 67.400 | 219.505 | 219.505 | 67,400 | 30.7054% | 0.765 |
| TO_RETURN OFF | e61c4a7903e040afa6bfdcbec5104588 | 64.782 | 231.249 | 231.248 | 64,782 | 28.0140% | 0.769 |
| TO_HOME ON | 0466c0f6c43549ae89a23c5c3657727e | 65.560 | 119.634 | 119.634 | 65,560 | 54.8005% · HOLD | 0.629 |
| TO_HOME OFF | be5370692a684b949f2bafe00adb2966 | 55.005 | 119.682 | 119.682 | 55,005 | 45.9593% · HOLD | 0.613 |

¹ Goal Accept와 동일 UUID Terminal 사이의 첫·마지막 Native Stats 수신 경계입니다. 공식 RTF는 누적 Sim/Native Real 차분 비율입니다. Native Stats의 RTF 필드 평균은 TO_RETURN 31.10%→28.73%로 별도 값입니다. WSL2 Native와 복원 DDS RTF의 최대 편차는 0.0044%p였습니다. ALL_ACTIVE는 첫 Accept부터 마지막 Terminal까지 이송을 포함한 연속 창으로 189.769/455.189초(41.69%)→175.763/472.501초(37.20%)입니다. 세 주행 창의 Sim과 Real을 각각 합한 보조값은 41.46%→36.85%입니다. 두 집계는 TO_HOME 경로 불일치 때문에 HOLD입니다. [Native·Steady 상세 경계](evidence/mvp_ecm_recovery/integrated_route_reversal_review.json)

같은 Native 창으로 자른 Gazebo World Pose XY의 누적 경로 길이를 각 arm에서 0–100%로 정규화했습니다. 101점의 위치와 sim stamp를 대조한 뒤, 누적 Native Real을 각 sim stamp에 선형 보간했습니다. 기존 경로 한도인 시작·종료 0.10m, 최대 편차 0.25m, 길이 편차 5%를 적용했습니다.

| 구간 | 길이 ON→OFF | 시작 / 종료 편차 | 101점 최대 거리 | 길이 편차 | 판정 |
|---|---:|---:|---:|---:|---|
| TO_TABLE | 5.349→5.354m | 0.0001 / 0.0071m | 0.0185m | 0.09% | 비교 가능 |
| TO_RETURN | 6.981→6.957m | 0.0067 / 0.0056m | 0.0502m | 0.36% | 비교 가능 |
| TO_HOME | 3.549→3.288m | 0.0055 / 0.1226m | 0.2296m | 7.37% | HOLD |

### 격차가 축적된 위치

| 경로 진행률 | TO_TABLE Δ µs/step | TO_RETURN Δ µs/step | TO_RETURN 실제 경과 Δ |
|---|---:|---:|---:|
| 0–10% | +14 | +316 | +1.82s |
| 10–20% | −108 | +210 | −1.08s |
| 20–30% | −102 | +121 | +0.52s |
| 30–40% | −283 | +222 | +0.76s |
| 40–50% | +370 | +354 | +0.74s |
| 50–60% | +295 | +216 | +0.38s |
| 60–70% | +165 | +175 | +0.32s |
| 70–80% | +139 | +388 | +1.68s |
| 80–90% | +330 | +438 | +2.09s |
| 90–100% | +276 | +538 | +4.52s |

- TO_RETURN의 첫 Native 시뮬레이션 1초가 실제로 3.256→3.644초 걸렸습니다. LOAD ACK부터 Goal Accept까지 Native Stats가 4개와 3개뿐이라 수락 전 격차는 NOT_MEASURED입니다. 후반 70–100%에서 총 실제 시간 증가 중 8.29초가 누적됐습니다. 10–20%에서는 스텝당 비용이 늘어도 시뮬레이션 시간이 0.713초 줄어 실제 여정 시간이 짧았습니다.
- 각 진행 구간에서 Native Real/Sim 단가 차이에 양쪽 평균 Sim Time을 곱해 스텝 진행 단가 기여를 계산했습니다. Sim Time 차에는 양쪽 평균 단가를 곱했습니다. 합은 실제 시간 차이이며 TO_TABLE은 단가 +5.361초와 Sim Time −0.156초의 합인 +5.205초입니다.
- TO_RETURN에서 선속도 0.03m/s와 각속도 0.15rad/s를 기준으로 Odom 상태를 분류했습니다. 0.02/0.10, 0.04/0.20으로 바꿔도 네 분류에서 OFF의 스텝 비용이 더 컸습니다. 양쪽 로그 모두 FollowPath 진행 실패·로컬 코스트맵 clear·Controller rate 경고가 각각 1회 있었습니다. 첫 Controller 시작에서 진행 실패까지 로그상 약 48.2초와 52.9초였고, OFF의 스텝 차이는 첫 1 Sim-s부터 있었습니다. 경로 갱신 로그는 214→226건입니다. 이 이벤트 수로 개별 갱신의 실행 비용은 알 수 없습니다.

| TO_RETURN Odom 상태 | Sim-s ON→OFF | Native Real-s ON→OFF | 평균 Wall µs/step ON→OFF |
|---|---:|---:|---:|
| 전진 | 56.320→54.100 | 184.320→193.139 | 3,273→3,570 |
| 회전 | 3.126→3.265 | 9.738→11.086 | 3,115→3,395 |
| 전진 및 회전 | 4.440→4.420 | 13.658→16.594 | 3,076→3,754 |
| 정지 | 3.514→2.997 | 11.790→10.429 | 3,355→3,480 |

TO_RETURN의 Native Stats 표본 사이 평균 스텝 시간 중앙값은 3.192→3.515ms이고 p95는 4.017→4.648ms입니다. 이는 약 100ms Native Stats 간격별 평균의 분포입니다. 개별 스텝 p95와 함수별 실행·대기 시간은 복원할 수 없습니다.

### CPU 및 수신 부하

프로세스의 자기 user·system tick을 PID와 시작 tick으로 묶어 차분한 기존 원본 분석을 재사용했습니다. Server 주 스레드는 별도 표본이며 프로세스 합계에 더하지 않았습니다. CPU-s/Wall-s는 샘플이 관측한 Wall이 분모이며 CPU-s/Sim-s와 CPU-µs/step은 Native 창 전체가 분모입니다. TO_RETURN 주 스레드 샘플 커버리지는 216.30/219.51초와 228.36/231.25초입니다.

| TO_RETURN 실행 경계 | CPU-s ON→OFF | CPU-s/Wall-s ON→OFF | CPU-s/Sim-s ON→OFF | CPU-µs/step ON→OFF |
|---|---:|---:|---:|---:|
| 관측 프로세스 전체 | 2,005.82→2,112.57 | 9.240→9.244 | 29.760→32.610 | 29,760→32,610 |
| Gazebo Server 전체 | 307.37→308.42 | 1.416→1.349 | 4.560→4.761 | 4,560→4,761 |
| Gazebo Server 주 스레드 | 165.55→175.66 | 0.765→0.769 | 2.456→2.712 | 2,456→2,712 |
| Gazebo GUI | 188.67→204.66 | 0.869→0.895 | 2.799→3.159 | 2,799→3,159 |
| Nav2 Controller | 100.08→112.66 | 0.461→0.493 | 1.485→1.739 | 1,485→1,739 |
| Owner Runtime | 261.49→273.91 | 1.205→1.198 | 3.880→4.228 | 3,880→4,228 |
| Safety Shadow + Native Contact | 229.40→240.32 | 1.057→1.052 | 3.404→3.710 | 3,404→3,710 |
| Native Recorder | 80.04→82.36 | 0.369→0.360 | 1.188→1.271 | 1,188→1,271 |
| ROS-Gazebo Bridge | 91.75→94.56 | 0.423→0.414 | 1.361→1.460 | 1,361→1,460 |
| RViz | 69.11→75.23 | 0.318→0.329 | 1.025→1.161 | 1,025→1,161 |
| 기타 | 677.91→720.45 | 3.123→3.152 | 10.058→11.121 | 10,058→11,121 |

TO_TABLE 전체는 9.952→9.967 CPU-s/Wall-s, 19.456→20.152 CPU-s/Sim-s이며 Server 전체는 2.622→2.565 CPU-s/Sim-s였습니다. Server 전체 비용의 방향도 구간에 따라 달랐습니다. 각 작업이 병렬로 겹치고 CPU와 Native의 수집 경계가 다르므로 +313µs/step에서 CPU 증가분을 차감해 특정 대기에 배정할 수 없습니다. [프로세스 역할과 CPU 원본 분석](evidence/mvp_ecm_recovery/original_archive_cpu_clock_review.json)

| Native Recorder 관측 DDS | 건수/Wall-s ON→OFF | 건수/Sim-s ON→OFF | CDR MB/Wall-s ON→OFF | CDR MB/Sim-s ON→OFF |
|---|---:|---:|---:|---:|
| TO_TABLE 전체 | 1,098.2→1,032.6 | 2,172.5→2,173.2 | 0.928→0.872 | 1.835→1.835 |
| TO_RETURN 전체 | 994.5→907.8 | 3,238.7→3,240.3 | 1.095→1.031 | 3.566→3.679 |

TO_RETURN 접촉 기록은 Sim-s당 Ground 449.4→429.6, Tray Dish 112.5→107.5였습니다. CDR은 DDS payload 크기입니다. 실제 디스크 쓰기와 Solver의 접촉점·반복은 미계측입니다. 전 실행 Recorder 큐 최대 19→183건과 Odom 원본 소비 지연 최대 3.175→3.776초가 남았으며 Recorder 드롭은 양쪽 0건입니다. TO_RETURN Pose는 DISH_QUEUE_WAIT 8,407→8,414건, 기록된 Pose 큐 깊이 2→2였습니다. 같은 구간의 UI status는 1,099→1,156건으로 양쪽 약 5.00건/Wall-s입니다. 전 실행 최대치·UI 이벤트 수와 TO_RETURN의 개별 콜백 또는 처리 지연을 연결할 자료는 없습니다.

## 가설과 병렬 실행 경계

```mermaid
flowchart TD
    U["Server PreUpdate"] --> P["Physics Solver"]
    P --> E["PostUpdate와 ECM Observer"]
    E --> N["다음 Physics Step"]
    P --> G["센서와 렌더 작업"]
    G --> B["Transport와 DDS Bridge"]
    B --> C["Controller와 Owner"]
    B --> Q["Safety Shadow와 Recorder"]
    C --> U
    G -. "스텝 차단 여부 미측정" .-> N
```

제어 출력은 이후 업데이트 입력이 될 수 있습니다. 이 경로에는 주 스레드와 병렬로 동작하는 작업이 포함됩니다. CPU 차이를 스텝 지연에 귀속하려면 어떤 스레드 또는 동기화 경계가 다음 스텝을 실제로 지연시켰는지 연결해야 합니다.

| 가설 | 상태 | 관측 및 판정 조건 |
|---|---|---|
| 추가 회전·정지·복구 때문에 주행량이 늘었음 | REJECTED_IN_TESTED_SCOPE | 경로 매칭, TO_RETURN 2,618 step 감소, 네 Odom 분류 모두 느린 스텝, 추가 진행 실패 없음. |
| Server 주 스레드의 스텝당 관측 CPU 비용 증가 | SUPPORTED | TO_RETURN 약 +255 CPU-µs/step. 동시 표본의 함수별 실행 시간이 있어야 Solver·센서·Observer 중 어떤 작업이 늘었는지 판단할 수 있습니다. |
| Server 주 스레드의 런큐 대기가 스텝 진행을 늦춤 | NOT_MEASURED | CPU pressure some 18.39→19.39%와 GUI·Controller CPU 증가는 후속 계측의 근거입니다. 같은 진척 구간의 주 TID runnable 대기 차이를 직접 확인합니다. |
| 적재·접촉으로 Solver 작업 증가 | INCONCLUSIVE | 적재 ID 동일, 관측 접촉 건수 감소. 양쪽 Solver 내부 반복·접촉점은 미계측입니다. 기존 A_ON 178,331 step과 적재 지지 68,125/68,125 및 독립 B 물리 재생 PASS는 기준군으로 재사용합니다. |
| 렌더러 선택만으로 정지 상태에서 역전 | REJECTED_IN_TESTED_SCOPE | Server D3D12·llvmpipe 양쪽에서 ECM OFF 개선. 통합 GPU 장치 단위 중앙값은 36→34%였고 PID별 GPU 대기를 설명하지 않습니다. |
| 스텝 중 렌더·동기화·I/O 차단 | NOT_MEASURED | GPU fence·Present·I/O 등 구체적 대기의 시작·종료를 해당 TID와 활성 스텝에 연결해야 판정할 수 있습니다. |
| 전체 DDS 수신 건수의 증가 | REJECTED_IN_TESTED_SCOPE | Wall-s당 감소, Sim-s당 건수 거의 동일. CDR 바이트/Sim-s 증가는 있으므로 개별 토픽 payload와 burst는 후속 후보입니다. |
| ROS·Owner·Recorder의 개별 큐 대기·소비 지연 | INCONCLUSIVE | 전 실행 큐 최대와 Odom 소비 지연 최대 상승. 토픽과 sample ID로 receive→take→consume을 결합한 구간별 비교가 필요합니다. |
| 실행 순서·호스트 상태 변화 | INCONCLUSIVE | 로그 디렉터리 시각 ON 15:43:49→OFF 15:55:23 KST. TO_TABLE Accept monotonic 187.832s→57.596s. 시작 전 온도·부하·클럭·부팅 ID, 첫 렌더·로딩 비용, 백그라운드·잔류 프로세스 동치성은 미확정입니다. |
| ECM OFF 미적용 또는 DDS·Native 시계 정의 차이 | REJECTED_IN_TESTED_SCOPE | 상세 출력과 실제 플래그 확인, 동일 바이너리, DDS 복원 같은 방향. PID별 GL_RENDERER, live MPPI batch 및 실제 DDS Discovery 동치성은 미확정입니다. |

## 최소 검수와 결과별 조치

| 항목 | 설계 |
|---|---|
| 기존 arm 재사용 | 기존 A_ON/B_OFF로 경로·시계·STOP·적재와 Physics 기준을 재사용합니다. runnable 대기와 맞춰 비교할 계측 arm은 양쪽 모두 필요합니다. CI와 정지 4셀의 원본을 참고군으로 유지합니다. |
| 추가 arm | 공통 진단 릴리스 SHA의 **B_OFF 1회 → A_ON 1회**. 기존 명시적 진단 Admission과 SentinelX·Level 5·`delegated-d.lock`으로 같은 Host에서 단독 실행합니다. Arm당 제한은 1,200초입니다. |
| 고정 조건 | WSL2 GUI·D3D12, World·로봇·동적 식기 3개, AI OFF, MPPI 2000, 속도·센서·카메라, I1 Odom 경계, Recorder·GUI FPS, STOP·UUID Cancel과 실시간 안전 계약. 바꾸는 변수가 ECM 상세 플래그 하나인지 실제 실행에서 대조합니다. |
| 사전 기록 | WSL boot ID·커널, 시작 전 CPU/GPU 부하·온도·클럭, 잔류 Gazebo/ROS 프로세스 및 GUI 설정. Server와 GUI의 실제 렌더러를 각각 수집합니다. 조회 불가 값은 NOT_MEASURED로 남깁니다. |
| 최소 계측 | Native Stats·Goal UUID·World Pose에 기존 `smartdish_qw_to_return_p2_schedstat.py`를 연결합니다. Server 주 스레드의 PID/TID·시작 tick과 CPU 실행 ns, runnable ns, timeslices를 monotonic bracket과 함께 저빈도로 누적 샘플링합니다. GUI·Controller·Owner 부하는 기존 표본을 재사용합니다. 2초 주기에서 시작하고, 양쪽에 같은 주기·기록 경로를 적용하며 probe CPU와 Wall 부담을 별도로 기록합니다. 같은 창에서 관측된 CPU와 runnable만 비교합니다. |
| 효과 선별 | TO_TABLE·TO_RETURN을 독립 판정합니다. 두 순서에서 방향이 같고 각 차이가 시간 정합·계측 오차보다 뚜렷하면 역전의 반복 관측으로 표시합니다. 부호 반전, 변화량이 계측 부담에 가깝거나 경로·STOP·시계 조건이 어긋나면 HOLD입니다. +3%p는 제품 개선 후보 선별의 기준으로 유지합니다. |
| 원본 보존 | Native·schedstat·Goal/STOP·Odom·렌더러·부하 로그와 Archive/Receipt의 SHA256, Source·Run·Job ID 및 시간 정합 오차를 기록합니다. 후속에 ETW가 필요할 때 Windows↔WSL 시간 오차를 같은 Receipt에 보존합니다. |

1. 역전이 재현되지 않으면 기존 결과를 단일 순차 쌍의 관측으로 유지하고 순서·시작 조건을 기준군 메타데이터에 남깁니다.
2. 역전이 재현되고 runnable 대기가 늘면 느린 진행 구간과 겹친 스레드를 좁힙니다. 경쟁 작업 하나의 경감 전후를 기존 안전 계약을 유지한 채 비교합니다.
3. 역전이 재현되고 CPU 실행만 늘면 Physics Solver와 센서·PostUpdate 경계에서 진단 집계를 비교합니다. CPU와 runnable로 설명되지 않는 간격이 커지면 직접 대기 추적 한 가지를 선택합니다. ROS 소비 증거가 구간과 정합될 때에는 해당 토픽 하나의 동일 sample ID에 receive→take→consume을 연결합니다.

이번 활동은 원본 재분석과 검수 설계입니다. 신규 WSL2 주행, CI 재실행, 제품 최적화 및 인수는 NOT_RUN입니다. SentinelX DESKTOP-EDHHFAG의 읽기 응답을 확인했습니다. 제품 원장의 active claim과 job은 비어 있으며 I2 재개 지점은 `READY_MVP_I2_CANDIDATE_ADMISSION_IMPLEMENTATION`입니다. TO_HOME·ALL_ACTIVE HOLD, Gazebo 종료 RED, 통합 역전의 원인 OPEN을 유지합니다. [제품 원장](MVP_RUNTIME_LIGHTWEIGHT_STATE.json)

## 추적성과 재현

- 검토 기준 제품 HEAD `6ba7d0c6999e92e08a6c9a15b57afa97d36a3662`, 자동화 HEAD `026aaecc5272d348b85cc9df1c4b060dfb6f3164`. 통합 실행 공통 PIN `846eb0055fb16d8eaebd6cbc913592fc24774e1e`.
- CI ON [47261093066](https://github.com/silverbjin/samsung_AXI/actions/runs/47261093066) · Source `5ce403f99daf6afc60e4ee18777ee064527b5a2b`. CI OFF [47263276014](https://github.com/silverbjin/samsung_AXI/actions/runs/47263276014) · Source `863892095413f517ef2786708d69fbe2fe6ea7a1`. [CI Archive SHA256과 기존 DDS 분석](evidence/mvp_ecm_recovery/original_archive_cpu_clock_review.json)

| 원본 식별 | A_ON | B_OFF |
|---|---|---|
| Run | 20261204T064200Z-306005 | 20261204T064200Z-306006 |
| SentinelX Job | job_9fc7b9503345 | job_6644cd4c3f03 |
| Archive SHA256 | `5abc7cde0e0c634e89afe5740375e0e322e70379578e68a6f4bf2ff0913a2c20` | `f77b0cadf43af24488e41d22a927ec0c3fcb54fb291f7a62ca2bd4b0ca37c194` |
| 기존 Raw Review Receipt SHA256 | `b01a306880730744d11f70347a07cb70f29e6709694abe29284f87ed53b0f680` | `abf46f6776ddf569b95f0e6b5b838be7257871c5267dab470bb1c7a39183725d` |
| Native Probe Receipt SHA256 | `fc6c8f9e97008bd51787d4a1476d0e964f9a737933d1043f98116413bb56dbe7` | `11d66639ffe906c80c205f4ecdd8382b3cd878659be3789d0e50a30678de7e5d` |

각 입력 디렉터리에 원본 `a04-live.tar.gz`와 추출된 `a04_live/`를 둡니다. 분석은 기존 pair 정규화 규칙과 Native RTF 게이트를 재사용합니다. 신규 도구가 사용한 파일은 검증된 Archive에서 읽은 SHA256 인덱스와 대조합니다.

```bash
python3 scripts/smartdish_mvp_ecm_route_reversal_review.py \
  --on /path/to/306005 --off /path/to/306006 \
  --output /tmp/integrated_route_reversal_review.json
```

[파생 JSON](evidence/mvp_ecm_recovery/integrated_route_reversal_review.json) · [A_ON JOIN](evidence/mvp_i1_e_20261204T064200Z-306005/join.json) · [B_OFF JOIN](evidence/mvp_i1_e_20261204T064200Z-306006/join.json)

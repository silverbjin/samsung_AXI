# SmartDish MVP WSL2 GPU·ECM 성능 검증

**판정.** WSL2 기본 셸의 llvmpipe와 제품 실행기의 RTX 3060 D3D12는 실제로 다른 경로입니다. 정지 GUI에서는 Gazebo Server의 D3D12 사용이 CPU 비용과 스텝 시간을 줄였습니다. ECM OFF의 이득은 두 렌더러에서 모두 양수였으므로 정지 조건의 렌더러 변경으로 통합 주행의 성능 역전은 재현되지 않았습니다. 통합 주행 원인은 OPEN이며 I2 재개 지점을 유지합니다.

## G0 기존 원본과 실행 환경

제품 시작점은 533390fca5a816b4e82afcf4b2a70ac4edff297b, 자동화 시작점은 18dee75b4fce2e2f2033c017481c8a2eff2364dc입니다. 양쪽 MVP 원장에서 기존 I2 재개 지점 READY_MVP_I2_CANDIDATE_ADMISSION_IMPLEMENTATION과 활성 Claim 없음이 확인되었습니다.

| 비교 범위 | ECM ON | ECM OFF | 기존 판정 |
|---|---:|---:|---|
| CI TO_RETURN · DDS | 52.3388% | 60.4410% | +8.1022%p |
| WSL2 통합 TO_TABLE · Native | 50.5462% | 47.5162% | −3.0300%p |
| WSL2 통합 TO_RETURN · Native | 30.7054% | 28.0140% | −2.6914%p |
| WSL2 정지 헤드리스 · Native | 90.7623% | 91.5483% | +0.7861%p |
| WSL2 정지 GUI · Native | 85.6725% | 87.7308% | +2.0583%p |

| 원본 | 실행 ID | Archive SHA256 |
|---|---|---|
| CI ON | [47261093066](https://github.com/silverbjin/samsung_AXI/actions/runs/47261093066) | 832875c89bfa98c8a5cb38140eaf32e3796431f4102ad386f5caaf52d532c315 |
| CI OFF | [47263276014](https://github.com/silverbjin/samsung_AXI/actions/runs/47263276014) | df9cbf683796e2ddaeddbe6d05e3594c35c9cfd9fd6f65deb18d64ad68e07d28 |
| 통합 WSL2 ON | 20261204T064200Z-306005 / job_9fc7b9503345 | 5abc7cde0e0c634e89afe5740375e0e322e70379578e68a6f4bf2ff0913a2c20 |
| 통합 WSL2 OFF | 20261204T064200Z-306006 / job_6644cd4c3f03 | f77b0cadf43af24488e41d22a927ec0c3fcb54fb291f7a62ca2bd4b0ca37c194 |

네 압축 원본에서 SHA256을 다시 계산했습니다. 기존 WSL2 정지 헤드리스 job_52773b2a7e10과 GUI job_cf86b64cd0af는 기록된 Receipt와 검증된 동일 바이너리를 재사용했습니다. 기존 통합 주행의 DDS Clock 복원 결과가 Native와 0.0044%p 이내로 맞았으며, TO_RETURN에서 OFF일 때 장치 단위 GPU 중앙값 36→34%, DDS 수신 995→908건/Wall-s입니다. 두 지표 모두 GPU fence의 대기 시간을 나타내지 않습니다. [기존 ECM 증거와 Receipt](MVP_ECM_CI_WSL2_PERFORMANCE_RECOVERY_EDU_KO.md)

| 경로 | 실행기 설정 및 로그 | 장치 귀속 |
|---|---|---|
| CI Gazebo Server | CI Docker env llvmpipe, 소프트웨어 강제, LP_NUM_THREADS=2, affinity 4개. 두 실행에서 Ogre2와 FSAA 4 미지원 → 1 fallback 로그 | 소프트웨어 사용은 실행기 설정·fallback 증거. 프로세스별 GL_RENDERER 문자열은 미보존 |
| WSL2 기본 SentinelX 셸 | 현재 glxinfo 기본 경로 llvmpipe, Accelerated=no | 사전 검사 셸 |
| WSL2 통합 주행 실행기 | 두 Archive renderer.log에 RTX 3060 D3D12, Accelerated=yes. SentinelX 제품 실행기가 GALLIUM_DRIVER=d3d12와 NVIDIA 어댑터를 명시 | 실행 전 GLX 검사. 동일 Archive의 Gazebo Server·GUI는 별도 PID이며 역할별 GL_RENDERER 미보존 |
| WSL2 통합 주행 RViz | 두 Archive에 OpenGL 4.6, GLSL 4.6 로그 | renderer 및 어댑터 이름 직접 미보존 |
| WSL2 현재 제품 환경 사전 검사 | NVIDIA 명시 후 D3D12 RTX 3060, Mesa 25.2.8, Accelerated=yes. EGL X11/Wayland 초기화 가능, GBM 초기화 실패 | 사전 검사 컨텍스트. EGL 플랫폼 성공만으로 장치·빠른 경로를 판정하지 않음 |

호스트는 Windows 11 빌드 26200, NVIDIA 드라이버 32.0.16.2101, RTX 3060 1개, i7-11700F 8코어/16논리 CPU였습니다. Ubuntu-24.04의 관측 CPU affinity 16개, cgroup quota 제한 없음, WSL2 커널 6.18.58.1, WSLg 1.0.79, 사용자 배포판 Mesa 25.2.8입니다. Windows GPU Engine 카운터와 wpr.exe가 확인되었습니다. SentinelX 프로세스 토큰은 비관리자 권한이었고 `/proc/sys/kernel/sched_schedstats`가 없었습니다.

```mermaid
flowchart TD
    C["CI Gazebo Server · llvmpipe"] --> D["DDS /clock · Nav2"]
    C --> S["Ogre2 센서 렌더링"]
    W["WSL2 Gazebo Server"] --> T["Ogre2 LiDAR · 트레이 센서"]
    W --> R["Bridge · Nav2 · Shadow · Recorder"]
    G["별도 Gazebo GUI"] --> M["WSLg · Windows Present"]
    U["RViz"] --> M
```

## G1 실제 비교

기존 정지 Fixture에서 같은 D3D12 GUI를 유지하며 Gazebo Server의 Gallium 변수만 대조했습니다. World, 동적 식기 세 개, LiDAR·카메라 정책, Observer 바이너리는 기존 A_ON 원본을 사용했습니다. 정지 검수 범위에는 ROS 2 제품 제어가 포함되지 않습니다.

| ECM ON 정지 GUI | Server llvmpipe | Server D3D12 |
|---|---:|---:|
| Native RTF | 79.5800% | 82.9594% |
| Wall Time / Physics Step · 평균 | 1,256.60µs | 1,205.41µs |
| Server CPU / Sim-s · 관측 구간 추정 | 2.285 CPU-s | 1.723 CPU-s |
| GUI CPU / Sim-s · 관측 구간 추정 | 0.973 CPU-s | 0.920 CPU-s |
| Server 주 스레드 runqueue 대기 · 약 9초 | 1.54ms | 1.26ms |
| Server 전체 매칭 스레드 runqueue 대기 합 · 약 9초 | 59.32ms | 37.66ms |
| LiDAR Sim-s / Wall-s | 10.00Hz / 7.95Hz | 10.00Hz / 8.31Hz |
| LiDAR 배열 / 트레이 이미지 콜백 | 360 / 0 | 360 / 0 |
| 지지 검수 / Gazebo Server 종료 | 8,091/8,091 / CLEAN | 8,093/8,093 / −11 RED |

D3D12의 +3.3794%p는 이 정지 비교에서 관측한 렌더러 선택 효과입니다. Server CPU 감소와 평균 스텝 51.19µs 단축이 동반됐습니다. Scheduler 대기 값은 실행 가능한 스레드의 Linux runqueue 대기이며 GPU fence 시간과 구별합니다. Windows GPU Engine에서 두 arm 각각 7개 표본을 확보했으나 Windows context를 Gazebo의 Linux Server/GUI PID와 1:1 매칭하지 못했습니다. 당시 WSL 시작을 포함한 첫 시계 브래킷 폭은 3.56초여서 1초 단위 Copy/Present 순서의 인과 분석은 HOLD입니다.

최초 계측은 Ogre2 로그 경로 분리를 기대했으나 설치된 gz-common에서 GZ_HOMEDIR는 운영체제 홈 변수 이름을 가리키는 C++ 매크로였습니다. 두 arm의 정규화 World와 파일 SHA를 재검증하고, 실제 PID에서 Server의 gdrv 스레드 또는 llvmpipe-0~15, 양쪽 GUI의 gdrv·QSGRenderThread를 회수했습니다. 기본 Ogre2 로그에서 마지막 Server의 llvmpipe renderer도 확인했습니다. G2는 이 ON 두 arm을 재사용하고 라이브 GPU 장치 FD·라이브러리와 역할별 프로세스 환경을 기록하도록 보강했습니다. [G1 터미널 및 해시 증거](evidence/mvp_gpu_ecm/g1_ecm_on.json) · [gz-common5 환경 상수](https://github.com/gazebosim/gz-common/blob/gz-common5/include/gz/common/Util.hh)

## G2 렌더러와 ECM의 교차 비교

| Gazebo Server 렌더러 · GUI는 D3D12 고정 | ECM ON Native RTF | ECM OFF Native RTF | ECM OFF 효과 |
|---|---:|---:|---:|
| llvmpipe | 79.5800% | 83.1381% | +3.5581%p |
| RTX 3060 D3D12 | 82.9594% | 84.4059% | +1.4464%p |
| D3D12−llvmpipe | +3.3794%p | +1.2678%p | −2.1116%p |

D3D12는 ECM 상태를 고정한 두 비교에서 모두 빠르지만, ECM OFF의 추가 개선은 정지 조건에서 약 2.11%p 더 작았습니다. 두 ECM 효과의 방향은 같았습니다. 네 셀은 각 1회이며 ECM ON과 OFF 검수는 별도 순차 실행입니다. 라이브 드라이버 증거 수집을 G2에서 보강했으므로 ΔΔ는 관측량으로 남기고 반복 분산 및 교차 오버헤드 보정은 미측정으로 표시합니다.

| ECM OFF 정지 GUI | Server llvmpipe | Server D3D12 |
|---|---:|---:|
| 평균 Wall Time / Physics Step | 1,202.82µs | 1,184.75µs |
| Server CPU / Sim-s · 관측 구간 추정 | 2.168 CPU-s | 1.672 CPU-s |
| GUI CPU / Sim-s · 관측 구간 추정 | 0.938 CPU-s | 0.859 CPU-s |
| Server 스레드 runqueue 대기 합 · 8.00/9.00초 표본 범위 | 46.20ms | 40.42ms |
| LiDAR Sim-s / Wall-s | 10.00Hz / 8.32Hz | 10.00Hz / 8.44Hz |
| LiDAR 배열 / 트레이 이미지 콜백 | 360 / 0 | 360 / 0 |
| Gazebo Server / GUI 종료 | 0 / 0 | −11 RED / 0 |

| 역할 | 실제 프로세스 증거 |
|---|---|
| G2 Server · llvmpipe | PID 468, llvmpipe 작업 스레드 16개, Gallium 라이브러리, /dev/dxg 열린 FD 없음 |
| G2 Server · D3D12 | PID 646, gdrv, libd3d12·libdxcore, /dev/dxg 열린 FD, NVIDIA 어댑터 설정 |
| G2 GUI · 두 arm | PID 469/647, gdrv, libd3d12·libdxcore, /dev/dxg 열린 FD |
| RViz 별도 Passive 실행 | 기존 설정 파일 SHA 동일. rviz2:gdrv0, libd3d12·libdxcore 및 /dev/dxg 열린 FD로 확인. 초기 종료를 안정화한 재검은 exit 0 |

정규화 World SHA256은 네 셀 모두 `9d18b9ab96613787898bb73cff567e37e347d6e7413d4d93acad34db208c3ce6`입니다. 원래 Observer 바이너리 SHA256과 GUI 설정 SHA256도 네 셀에서 일치했습니다. Native Real/Steady 비율은 0.999995~1.000040입니다. Windows GPU Engine은 G2에서 각 7개 유효 시간창 표본을 얻었고 시작 전·종료 후의 좁은 WSL↔Windows 시각 브래킷은 111~124ms였습니다. GPU 카운터는 Windows context 단위이며 Linux PID별 queue·fence와 매칭되지 않았습니다. 빠른 순서 판정과 Copy/Present 완료 지연은 NOT_MEASURED입니다.

Native Stats 연속 샘플의 Real Time 차이를 iteration 차이로 나눈 약 100ms bin별 평균의 p50/p95는 ECM ON에서 llvmpipe 1,198.30/1,670.75µs와 D3D12 1,159.70/1,529.88µs, ECM OFF에서 llvmpipe 1,153.87/1,599.13µs와 D3D12 1,143.10/1,480.40µs였습니다. 이 값은 bin 평균의 분포입니다. 개별 Physics Step, GPU readback 및 GUI frame time의 p95/p99를 직접 계측한 값은 없습니다. 표본 수, p99와 시계 자료는 Receipt에 보존합니다.

원격 Job은 G1 `job_bd09016b672f`, Source `a8fc6d784396129de01bc0698c58ce5ff61284f1`, Receipt SHA256 `da08dabe46108ca5b39ca815766b47b4cc3e0330705f8fd5a5a6ada27766babb`입니다. G2는 `job_6e15ea14b000`, Source `64cf92b8087d0d5e4076956c04ab0ef7b4efd8d3`, Receipt SHA256 `7cebec52085fa36b90e0a86abf00157bc20273e3933b409007d81ac1790101c5`입니다. 두 Receipt와 모든 기록 파일의 SHA256을 호스트에서 재검증했습니다. 새 원본은 SentinelX 정지 검수 디렉터리의 개별 파일과 Receipt입니다. 제품 Archive를 생성하는 주행을 추가하지 않았습니다. [G2·역할별 드라이버·스텝 분포·RViz 검수 증거](evidence/mvp_gpu_ecm/g2_ecm_off.json)

## G3 가설 판정과 후속 개발

| 가설 | 판정 | 근거 |
|---|---|---|
| SentinelX 기본 셸의 소프트웨어 렌더링 | SUPPORTED | GLX 기본 llvmpipe, 제품 설정 D3D12. 실제 정지 Server도 설정별로 다른 라이브 스레드·라이브러리·장치를 사용 |
| 렌더러 선택이 정지 성능 및 ECM 효과 크기에 영향을 줌 | SUPPORTED | D3D12에서 Server CPU/Sim-s 약 23~25% 감소. 두 ECM 상태의 평균 Physics Step 단축. ΔΔ −2.11%p 관측 |
| 소프트웨어 렌더링 또는 D3D12 선택만으로 ECM 효과가 역전됨 | REJECTED_IN_TESTED_SCOPE | 정지 GUI에선 두 렌더러 모두 ECM OFF 효과 양수. 과거 통합 주행 Archive의 프로세스별 렌더러 직접 증명은 없음 |
| 제품 센서의 GPU readback, WSLg Copy/Present가 이동 구간을 지연 | INCONCLUSIVE | 고정 CPU/GPU 비교에서 LiDAR Sim-Hz와 형상 일치. GPU fence 및 프레임 완료의 제품 구간 계측은 NOT_MEASURED |
| 제품 부하와 동시 실행되는 Server 주 스레드의 Critical Path 변화 | INCONCLUSIVE | 정지에서 스레드별 CPU 및 runqueue는 측정, 기존 통합 주행은 원본 CPU/PSI만 있어 스텝 대기 귀속이 남음 |
| 새 샘플러의 부하가 효과 크기에 기여 | INCONCLUSIVE | 정지 유효 구간의 Linux 프로브 실행 경과 합 124~162ms. 계측 ON/OFF 대조와 Windows 샘플러 CPU/ETW 부하는 NOT_MEASURED |

제품 실행기는 이미 D3D12와 NVIDIA 어댑터를 명시합니다. 검수 결과에서도 RTX 3060 경로가 가장 빠르므로 현재 설정을 제품 후보로 재실행할 이유가 없습니다. G3 신규 제품 주행은 NOT_RUN입니다. 기존 TO_HOME/ALL_ACTIVE HOLD, 통합 주행 종료 RED, QA_FULL 및 안전 계약을 유지합니다. 이번 정지 검수에서도 D3D12 Server는 2/2 exit −11, llvmpipe Server는 2/2 exit 0이었습니다. 이 연관성은 종료 경계에 한정되며 원인은 OPEN입니다. 수동으로 같은 승인 경계의 Job과 Receipt를 JOIN했습니다. Level 5 자동 종료 이벤트 재개는 NOT_RUN입니다.

다음 제품 단위는 기존 I2 MPPI 1500 Candidate Admission입니다. 이후 이미 승인된 실주행 계측에 동일 UUID의 TO_RETURN Server 주 스레드 runqueue·CPU와 Controller/DDS/렌더 대기를 함께 수집하십시오. CPU affinity나 GPU 설정을 동시에 변경하지 않으면 MPPI의 구간 효과와 남은 Critical Path를 분리해 해석할 수 있습니다.

정지 재현은 해당 Source SHA의 체크아웃과 기존 ROS Jazzy Owner overlay에서 실행합니다.

```bash
python3 scripts/smartdish_mvp_ecm_detail_fixture.py \
  --source "$TESTED_SHA" --out "$EXACT_DIAGNOSTIC_STATE_PATH" \
  --gui --metered-only --gpu-contrast on
```

G2는 Source SHA와 `--gpu-contrast off`를 사용합니다. Fixture가 `delegated-d.lock`을 획득하고 13,000 iteration에서 종료합니다. 비교는 4,096~12,288 iteration 중 Native Stats 유효 경계에 적용했습니다.

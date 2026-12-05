# I5 실제 GUI + render sensor + receive-only bridge 정지 비교

- 기존 product I3 원본 shape, 3개 식기, 28 Contact sensor, GPU LiDAR, IMU, tray640x480 trigger 센서, 기존 observer 복원. 원본 bridge 46 entries 중 ROS_TO_GZ cmd_vel/trigger 2개 제외, 44개 GZ_TO_ROS 보존. Nav2/Owner Runtime/제품 transfer/Native Recorder 미실행, 명령 및 모션 권한 없음. WSL2 GUI D3D12 NVIDIA RTX3060. 제품 인수 아님.
- A: job_acf021122cee, source 84b09a05803db0ab6475e373cf06d754d0e56e06, CI47490347686. 10000 ECM steps 후 server 비정상 종료, 최초 runner가 rc를 남기지 않았음. GUI log D3D12 Removing Device 기록은 인과 증명 아님. raw trace 마지막 일부 잘림. 원본 변경 없이 9800-row prefix 파생 검수( 52f3a6ce34a061dca80ea63c14be4e8a83e974a6 ). A 실험 재실행 안 함.
- B: job_4c1d4a3e6e17, source 52f3a6ce34a061dca80ea63c14be4e8a83e974a6, CI47490659912. server returncode -11, ECM 10000 완전, 동일 9800-row prefix. 기존 Owner teardown diagnostic-only 정책을 적용했으나 trace tail HOLD 및 physical HOLD 유지.
- probe SHA 동일 a65ffa99059dc186e61ba086c44d42499666e70e10290d7e12fdcedadb1dd65e; normalized scene 및 receive-only bridge hash 일치. 원본 trace/ECM/ROS 수신 hash 재검수 script_job_277119b7e6c64bf7b07888ddadf4ca01. 각 4900-row settled prefix와 4899 연속 entry intervals, CPU/RAW clock partition 확인. 전체 원본 tail 복원이나 formal BAAB PASS 아님.

| μs/step (CPU, 별도 표기 제외) | A empty | B loaded |
|---|---:|---:|
| DART World | 159.571 | 674.335 |
| DART Solver | 128.109 | 625.294 |
| Physics Update matched | 244.628 | 840.725 |
| Main thread entry→entry | 563.935 | 1066.518 |
| Main outside Physics | 319.307 | 225.793 |
| RAW wall interval | 1024.821 | 1371.279 |
| Diagnostic RAW RTF (%) | 97.578 | 72.925 |

A/B 각각 scan101, odom500, tray frames0, loaded dish pose 200/each. B c00010000, c0259989 수신, pose stationary, direct support 5000/0/0. 상단 간접 지지 미입증. No actual product STOP/CM proof. Loaded main CPU 1.067ms vs original full product TO_RETURN 2.168ms, cross-scope gap 1.102ms, not causal attribution. RTF35.28% product baseline vs 72.92% diagnostic. Physics alone accounts for most isolated loaded increment, outside Physics CPU decreased in this single A/B. Do not claim repeated measurement or product performance increase.

## Original I3 pressure re-read
Original resource_samples SHA verified. cgroup CPU pressure some (%) TABLE23.34 / RETURN17.04 / HOME23.94; cgroup average CPU cores 10.05 /9.24 /10.16; quota throttled delta 0/0/0. Current host 16 logical CPUs, no cgroup quota. CPU pressure not higher in loaded leg; no causal proof that contention cannot affect per-thread throughput. I/O pressure some <0.03%. Existing I3 all_active RTF47.53% unchanged.

## Next admission
Use actual Owner runtime's existing transfer/arrival/STOP admission (no forged goal receipt or bypass). Need one targeted product-context instrumented baseline with phase-aligned empty/loaded stationary intervals, actual physics system / main thread CPU / RAW clock / scheduler runtime and wait / process resources. Prefer existing accepted path and avoid duplicate complete route if a separately qualified stop boundary is available. Any motion needs the existing admitted route contract; this diagnostic grants none. Compare real server Physics/World versus rest under full workload; then implement a single high-impact safe optimization. Existing physical/STOP/sensors/AI-OFF contracts, raw RED/HOLD evidence preserved. No paid AI calls.

[Evidence](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_gui_rx_stationary.json)

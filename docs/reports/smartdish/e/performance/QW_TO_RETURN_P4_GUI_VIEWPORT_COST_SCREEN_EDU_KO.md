# P4 Gazebo GUI window-size cost screen — 교육용

## 방법
Actual WSL2 Gazebo Harmonic Sim8, explicit GALLIUM_DRIVER=d3d12, NVIDIA RTX3060 confirmed by glxinfo. Default shell glxinfo showed llvmpipe, explicit product env corrected; initial ros2 pkg lookup failed before execution until pinned install overlay sourced. No system config or package change. B1 world/robot SHA verified, only Observer output path redirected in derivative; original camera sensors (front/tray 640x480), contact, lidar, imu, geometry and physics unchanged. Spawn stationary waffle_pi at original position, no ROS motion bridge/goal, no Nav2/RViz/Owner Runtime. One continuous server, GUI process separate, isolated GUI HOME and config copies. A 1000x845 vs B 800x600 only, actual X11 viewable client window checked before/after each 12s sample. All 4 arms ABBA, 12000 physics iterations each. Per-process CPU from /proc stat ticks, same PID/start epoch, server constant. ECM tail time approximates RTF (flush granularity), not product Native RTF. Current GUI config pinned for this screen, not known historical GUI fingerprint.

| Arm | actual window | GUI CPU s | Server CPU s | diagnostic RTF % |
|---|---|---:|---:|---:|
| arm1_A | 1000x845 | 8.79 | 12.08 | 99.99512 |
| arm2_B | 800x600 | 8.22 | 11.86 | 99.99619 |
| arm3_B | 800x600 | 7.67 | 11.66 | 99.99717 |
| arm4_A | 1000x845 | 8.30 | 12.02 | 99.99639 |

GUI mean 8.545 -> 7.945 CPU s /12s, 7.02% reduction, 0.7121 -> 0.6621 cores. Window area -43.20%; not render target pixel count. Repeat relative A 5.73%, B 6.92%; short-window variation nearly same magnitude as observed effect. Combined GUI+Server 20.595 -> 19.705 CPU s, 4.32% lower. Server differences not causally isolated. RTF both ~100%, no saturation or product RTF estimate. Camera/scan samples before experiment and topic list unchanged after; no per-arm frame rates or image payload parity. ECM 74300 rows, bad0,gap0, not full physical/STOP QA. GUI exit0 4/4. ServerControl ACK true but server exit -11, RED. Independent post-run SIM_IDLE_PASS, original GUI and world/robot SHA unchanged. Wrapper exit0 does not mean server exit0. Harness original gui_remaining field placeholder; independent final idle check is actual residual evidence, not per-arm child census.

Decision PARK_VIEWPORT_SMALL_COMPONENT_EFFECT_NO_PRODUCT_RTF_EVIDENCE. No product launch/source or user config change; no additional motion. Retain result and fixture, no automatic additional GUI arm. Next verify supported GUI-only render rate/GUI plugin cost mechanism before any new display test; preserve Native Ingress positive evidence and unchanged next state (READY_NATIVE_INGRESS_CONTRACT_QUALIFICATION). No paid API, P3 frozen, shutdown RED/Owner HOLD. Original raw ECM files remain on Owner host. SHA/log output and exact result/config/source committed.

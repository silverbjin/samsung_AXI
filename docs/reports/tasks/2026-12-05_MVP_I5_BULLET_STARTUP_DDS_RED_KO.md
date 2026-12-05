# I5 Bullet actual Owner startup RED — DDS fault scope

First Bullet actual product attempt 20261205T083337Z-306029, 6f0c48000dbe98daeccbdac7828d3b16bdf9562d, job_a8c19caf5417. Both Localization and Nav2 explicit startup ACK, effective detector Bullet verified on 299 DART samples. No goal/direct velocity command, quiescence verified. First error ARCH_STARTUP_DATA_CHILD; Native Ingress /clock DDS_MESSAGE_LOST, count31, accepted and committed911, QoS event1. FastDDS SHM port7003 open_and_lock_file warning observed; causal relationship not established. No DDS gate relaxation, no system SHM cleanup or QoS change.

Original archive SHA and selected raw members verified in script_job_263da5e03d074d2ea6b72dfc90b1662f. Pre-goal complete 2117-step interval RTF69.395%, main872.327us, physics621.184us, solver228.047us. Not matched loaded route, no product improvement claim. Original RED and all physical/transport gates preserved.

Decision: one bounded same-runtime configuration retry with fresh run identity; do not repeat ODE baseline, change physics, relax DDS events, or expand diagnostics. If recurrence, investigate Native Ingress startup transport readiness specifically before any further route retry. Actual first event consumer started after terminal, recovered existing receipt and Level5 CI 47500323621 passed; separate from prior genuine INOTIFY success.

[Evidence](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_bullet_startup_dds_red.json)

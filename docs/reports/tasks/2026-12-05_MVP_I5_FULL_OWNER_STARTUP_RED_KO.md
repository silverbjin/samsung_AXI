# I5 actual full Owner server probe — startup RED and scoped repair

Actual WSL2 Owner run 20261205T075719Z-306027, source 01bae9ae33489abc51423ca29200419470c8d0f2, SentinelX job_81571bf99f75, exit1. 227404 physics rows, 227372 world rows, 2274 scheduler samples, 227400 ECM rows. Archive and selected member hashes verified by script_job_3fa8369610bd46079e3720eace43fe60. Raw trace tail preserved. All product motion/transfer absent, goal count 0, direct velocity count 0, quiescence true. Original RTF80 acceptance HOLD.

First error E_NAV_STARTUP_DISCOVERY_TIMEOUT. Last discovery missing exactly amcl/map/tf; all other observed flags true. Navigation manager STARTUP never called. Localization manager automatically requested map_server configure; map loaded successfully but log contains failed to send response to /map_server/change_state (timeout). No proof that probe itself caused timeout. Existing P3 explicit localization manager startup once is the lowest-scope repair: defer localization autostart until existing service discovery, fresh sensors and STOP are verified. Do not retry an ambiguous state-changing request; keep existing 200s aggregate startup budget and safety contracts.

Late pre-goal interval (monotonic discovery deadline minus 10 to minus 1 seconds) contains 8055 complete matched steps. CPU main 716.658us, physics442.532us, outside274.126us, World267.806us, Solver207.854us, RAW wall1144.269us, RAW RTF87.392%. Scheduler sample 81, 8000 covered steps: runtime716.988us/step, wait9.228us/step, RAW1144.967us/step; residual418.751us is not attributable to a specific wait source. No Nav2 active route/Owner product runtime, no loaded comparison, no improvement claim. Scheduler read average CPU55.098us per sample (~0.551us/step), actual instrumentation total overhead not established.

Next only repair localization startup ordering and re-admit one exact full Owner probe run. Product/automation terminal closure is distinct from a PASS; no previous successful acceptance replay.

[Evidence](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_full_owner_startup_red.json)

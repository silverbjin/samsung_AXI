# Component / interface contract (proposed)
| Owner | input | output | constraint |
|---|---|---|---|
| A | /collection/nav_goal, nav_cancel_request, dish_transfer_request; /odom,/scan,/clock,/amcl_pose | existing nav_result/nav_cancel_result/dish_transfer_result; real UUID terminal stop | sole action owner; no direct cmd_vel |
| D | /collection/request, nav/transfer/capture results, stability, staff_confirm | /collection/status, nav_goal, capture_request, ai_check_request | existing schema2; mode immutable per mission; OFF skips C/capture/staff only |
| C | actual tray image, capture_result, ai_check_request | /collection/stability | same interpreter, exact RGB, once; ON only; private model never CI |
| Safety | latest raw robot/dish/contacts, TF/odom/scan/clock, CM lease graph | internal typed safety report with run/request/leg/UUID, source and received timestamps, health sequence and fault code | missing/mismatch/expiry unknown fail closed, no observer approval |
| Recorder | original DDS and event receipts | bounded original records + explicit gap/overflow/error receipt | no nav/CM/transfer mutation; no restamp/interpolation; no blocking writer on control |
| B | sealed archive & mode manifest | independent safety/function/integrity QA results | no control publisher; strict contact replay and hashes |
| E | B result/actual L3 and child exit | release ledger | immutable source, no main before approval |
ROS interface existing /collection/* std_msgs/String reliable volatile depth10; /navigate_to_pose action real UUID; /collision_monitor/get_state and existing /request_nomotion_update. Internal safety interface deployment/QoS/lease must be proven before activation; don't invent public schema or change timeout. Raw DDS /tf /tf_static with original edge header and receive monotonic; raw poses /smartdish/... existing names from manifest; no fabricating unavailable transform. Exact edges map->odom and odom->base_footprint individually observe; also exact map->base lookup. Preserve native clock domains. Evidence contract v2 backward-compatible additions only, B must explicitly validate mode and required artifacts. No private raw archive paths.

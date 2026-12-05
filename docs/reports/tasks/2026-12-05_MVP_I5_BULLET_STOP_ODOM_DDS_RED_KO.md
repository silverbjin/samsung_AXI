# I5 Bullet STOP Odom DDS RED — 실제 전송 경로 진단

20261205T090524Z-306031, archive 99ce09276d338b6136e0f8cb6afa1495f426edc85c3467f82dabcaf37fe660d1, independent script_job_ece199b56c9b4731983be39b6c73acc5. World/manifest/receipt hash exact JOIN PASS. No goal or direct velocity, clock quiescent. STOP Odom ingress received1758, drained1397, reported DDS loss4, queue capacity256 high-water49, max consume delay1.452486s. App queue overflow not observed. Previous clock DDS loss31 in separate run; same root cause not established. No change to safety gate.

Actual FastDDS 2.14.7 / rmw_fastrtps_cpp 8.4.5. 2-process 300-message tests: LOCALHOST default, FASTDDS_BUILTIN_TRANSPORTS=UDPv4 and explicit UDP-only XML with LOCALHOST all received 300/300 but created FastDDS SHM port files. SYSTEM_DEFAULT + XML interfaceWhiteList 127.0.0.1 + unicast peers loopback received300/300, no new FastDDS SHM names, observed sockets bound 127.0.0.1. This is a component candidate, not permission to change existing LOCALHOST product guard. Existing product guard checks LOCALHOST in native and Python paths; no modification. Source: https://github.com/ros2/rmw_fastrtps and https://fast-dds.docs.eprosima.com/en/v2.14.8/fastdds/transport/shared_memory/shared_memory.html.

16 participant no-motion experiment dispatched job_18fee8fae17b, exact sequences, loss events, SHM names and owned UDP sockets. Compare default vs explicit loopback UDP. No product rerun until result reviewed. No paid AI, no system-wide changes.

[Evidence](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_bullet_stop_odom_dds_red.json)

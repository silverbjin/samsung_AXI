# G02-05-03 DBG01 actual original timing comparison
Previous GREEN run 46369996646 vs RED 46375197222. Exact accepted-to-stop windows, decoded original ROS CDR Header. Never substitute sim stamps or infer complete publisher delivery. Local directly decoded raw data:
|run|leg|clock RTF|Odom p99 gap ms|max Odom gap ms|
|---|---|---:|---:|---:|
|GREEN|TO_TABLE|.531|137.595|158.161|
|GREEN|TO_RETURN|.419|124.287|161.606|
|GREEN|TO_HOME|.508|146.539|183.422|
|RED|TO_TABLE|.408|213.425|265.065|
|RED|TO_RETURN|.285|216.282|299.958|
Red loaded Scan max receipt gap 800.326ms (first live gate fault Odom, not Scan). Different runner and observer work, no causal CPU claim. Independent read-only timing reviewer verifies original raw logical SHA, source/run/UUID, selected CDR hashes, header/receive gaps, optional resource counters and near-fault interval. Historical resource telemetry unavailable. Focused L0 and historical original replay CI pending. No product modifications or new actual run; actual DBG01 run 46378040439 in progress at immutable cd51505b.

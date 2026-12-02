# RTF07 baseline CPU attribution from Owner A original
Source f3185b76aeff48799aa8ce24219bb2774b199073, run 20261202T015656Z-17385, archive sha256 47771ceffebd11664806012b9bda1e3551d2eb881591a38cbe99a5ace6dd76ab. Original archive and internal hash verified previously. Read-only SentinelX on same host. Process identity matched by PID and start_ticks in first/last resource samples within each accepted-to-terminal interval. CPU utilization = delta user+system ticks / CLK_TCK / elapsed seconds * 100, one core = 100%; totals include all stable PID processes (not host total). Table 84 samples 99.213s; Return 206 263.807s; Home 134 155.221s.
| role | TO_TABLE % | TO_RETURN % | TO_HOME % |
|---|---:|---:|---:|
| A main |118.50|117.00|118.81|
| Gazebo server |127.00|132.62|126.97|
| Gazebo GUI |80.73|82.91|78.81|
| bridge |49.65|39.27|48.85|
| RViz |94.35|92.58|89.23|
| Python raw recorder |108.36|107.57|108.32|
| Safety/TF process |107.24|106.80|107.70|
| stable process sum |1113.41|1065.99|1133.65|
| CPU PSI some avg10 median |29.86|24.57|30.36|
| I/O PSI some avg10 median |0|0|0|
Native RTF 42.29%, 25.05%, 40.51%. Loaded return slower even though sampled stable PID CPU sum lower than other legs; CPU pressure is material, not a sufficient causal explanation for the loaded leg. Gazebo server increases modestly. No I/O pressure in median does not rule out per-thread I/O stalls. Prior RTF04/05 isolated CPU savings are not directly transferable to full product. Next actual four-arm screen must use same passive RViz profile; do not compare its A to historical default-RViz A as an isolated optimization effect. Quantify loaded physics/contact cost and observation overhead separately if RTF remains low. A shutdown RED retained; not strict matched baseline. No user system settings changed.
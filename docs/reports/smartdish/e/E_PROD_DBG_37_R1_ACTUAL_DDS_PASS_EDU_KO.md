# DBG37 R1 실제 DDS L1 독립 검수
기능 PIN 7bea92f7edeed6395e18cc91ee55c0f093985711, Run 46327228620 attempt1 Job141548728142 completed/success, Artifact15336805379. ZIP 직접 SHA256 d965a7e2a81f3408507306c359e86a6ae5db14ec61bee1944ce08f63be827430 일치; 정확한 내부 165/165 해시 및 source SHA, 13 case/domain/verdict, publisher/load exit0, raw received↔published stamp 매칭 확인.
|case|max gap s|new zero dwell s|outcome|
|---|---:|---:|---|
|normal|.101|1.001312|VERIFIED|
|gap_recovery|.557|1.016205|VERIFIED|
|executor_200ms|.206|1.003811|VERIFIED|
|executor_550ms|.556|1.053125|VERIFIED|
|executor_mid_gap|.451|1.059298|VERIFIED|
|cpu_io|.105|1.035201|VERIFIED|
|publisher_stop|.101|0|TIMEOUT|
|persistent_gaps|.453|0|TIMEOUT|
|duplicate|.101|0|TIMEOUT|
|reverse_header|.101|N/A|GUARD_FAILED ODOM_EPOCH_INVALID|
|nonfinite|.101|N/A|GUARD_FAILED NONFINITE_ODOM|
|moving|.105|0|TIMEOUT|
|short_dwell|.101|.700727|TIMEOUT|
Independent raw calculation reset on >.3s gap, velocities .01/.02, final freshness .3s, dwell >=1s; negative injection observed from raw messages. CPU 3.369s, 260046848 bytes. Prior L0 134/134 scope reused (only harness ownership correction). DBG37 implemented 13 isolated actual DDS cases PASS; not Gazebo physical proof, packet shaping or actual Gazebo /clock discontinuity. DBG38 next; final same SHA suite and owner HOLD.

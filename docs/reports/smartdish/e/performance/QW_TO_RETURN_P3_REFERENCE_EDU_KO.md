# P3 원본 route reference 및 검수 gate 검증

- gate PIN 4a4f852ca6e8c90be14833146f63738204e5a190, 단위 테스트 7/7 PASS. SHA lease, delegated-d.lock 획득, 신규 simulation 없음.
- A1 원본 SHA 177495a0163908a16753735fbd32ee00d4d4a3080a853ad127cb65fed7ac1b3f; reference SHA 4722b38fdda9bca31fd9f98d9ca15e3b8106c67d5e9a46f2111d671f3ca6cefb; 실제 goal UUID bc58c05819c64da09b8ce5eea70c92d8.
- Native 1945 samples, ECM 66980 steps, TO_RETURN RTF 33.9132%, 실제 path 6.972571m, world start [2.661903685538742,-1.8168516671516493], end [-3.738292650838164,-0.5909851889052014]. 101 arc-length points 저장.
- reference는 경로 검수용, 신규 P3 BAAB arm 또는 제품 인수 증거로 사용 금지. 경로 매칭 0.10m endpoint / 0.25m sample / 5% length는 진단 기준 제안, 기존 안전 게이트 변경 아님.
- 다음: 기존 A04 CI-only run_missions의 안전 경로를 재사용하는 명시적 별도 진단 admission/runtime 구현, raw STOP/ECM 독립 검수 연결. 제품 session 및 승인 우회 금지. 실제 P3 모션 미실행.

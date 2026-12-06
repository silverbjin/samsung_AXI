# A03 실제 위임 GUI 인수 — run501 종료 보고서

사용자의 명시적 승인으로 수동 TTY/GUI 조작을 SentinelX 한 회 위임 실행으로 전환했다. 동일한 기존 UI READY/transport/start 버튼, 안전 경로, 2ms/MPPI1500/Bullet 설정을 사용했다. 위임 표시와 동의 receipt를 보존했다. 수동 클릭으로 재라벨하지 않았다.

- PIN: 73ae48905ab45d8ec746ad2f22e42abd0c588a2a; run: 20261206T155452Z-501; SentinelX job_c3767e106ba0 종료 exit1, 192.62s. 원본 archive SHA256 263f87efc03f7185904fb9d63bf44e317301dbcd7a9388eea0b9b1b6491a3bab; 내부 파일 171개 검증.
- 실제 TO_TABLE 성공·정지 1.323896s, LOAD ACK 식기 3개 ID 158/163/168, TO_RETURN 취소·정지 1.321158s, TO_HOME 미실행. 직접 속도 명령 0.
- Native RTF TO_TABLE 94.3801%, 취소 전 TO_RETURN 87.5912% (77 samples, 전체 적재 구간 및 formal RTF80 PASS가 아님). 기존 run435 90.80% 성과 보존.
- E_POSE_PENDING_GAP: 마지막 채택 로봇 sim stamp 100.150s; pending oldest 100.200s; latest 100.450s, gap 300ms > 250ms. Dish00/01에서 100ms 간격, dish01의 100.202s 샘플 미관측, 다음 100.252s는 52ms 차이로 50ms bracket 후보 밖. 수신 원본 기준 관측이며 발행단 미측정으로 DDS/발행/브리지 원인 미확정.
- Native Ingress 85,600 received=committed, QoS event 0; STOP Odom received5332/drained5176/pending156, lost0/overflow0. 관측된 별도 pose topic 문제를 DDS 전체 무손실로 해석하지 않는다.
- 기존 안전 guard가 취소 및 정지를 수행했다. lifecycle ACK3, writer exit/정리 완료. Gazebo 종료 segfault는 진단 전용으로 보존. 독립 전체 B/Shadow/RTF 검수는 runner exit1로 수행되지 않았다.
- A03 인수 HOLD. 다음: 원본 pose queue/callback replay를 통해 50ms bracket의 수신 공백과 소비 정책 문제를 구분하고, 250ms/0.5s 안전 조건 및 원본 증거 계약을 완화하지 않는 최소 수정만 검수한다. 동일 run 재실행 금지, 추가 실행은 새 PIN/ID로만. A04/병합/신규 자동화는 진행하지 않는다.

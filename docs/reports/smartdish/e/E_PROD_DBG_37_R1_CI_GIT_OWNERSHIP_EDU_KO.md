# DBG-37 R1 — CI 컨테이너 Git 소유권 오류 복구

## 원본 RED
- 기능 SHA: 050b820f9a9dee19a90287ab47832de62858a711
- Run 46319616702 attempt 1, Job 141524441399, step 4 Prepare evidence and actual Jazzy dependencies: failure.
- 실제 로그: fatal: detected dubious ownership in repository at '/__w/samsung_AXI/samsung_AXI'; exit 128.
- checkout은 임시 HOME에서 safe.directory 등록; 후속 컨테이너 bash는 그 설정을 보지 못함. 정확한 UID는 로그로 미확인. apt와 colcon, 13 DDS case 실행은 NOT_RUN (step 5 skipped).
- Artifact 15332793307, 331 bytes, GitHub digest sha256:fdf5ae12d8cd8144127533e7a11dd38ce4dd2ad595e5e893475d4160732e92de; 업로드 메타데이터/로그 일치, ZIP 원본 자체는 미검증.
- 같은 SHA L0 Run 46319616646 attempt 1 Job 141524441201 success; Artifact 15333308385, digest sha256:0bd3f072282d14bfbc6ab876f7e7efe132975e292f0aeb68566c21e383605cfd.

## 독립 로컬 RED/GREEN
임시 root 소유 Git 저장소를 만들고 nobody UID, HOME=/nonexistent로 git rev-parse 실행: exit128, 동일 dubious ownership 메시지. 같은 repo에 git -c safe.directory=<exact path> rev-parse HEAD: exit0. Git 2.47.3. 실제 Jazzy container 재현은 CI에서 수행해야 함.
## 최소 변경
CI workflow의 SHA 검증 명령에만 정확한 GITHUB_WORKSPACE safe.directory를 명시. 기록한 source_sha.txt를 GITHUB_SHA와 비교. wildcard/global trust 없음. 제품 코드/계약/13 case/timeout 유지. 기존 L0는 제품 코드 불변으로 범위 제한 재사용 가능; DBG43 전체 동일 SHA 검수 필요.
## 상태
R1 CI GREEN 및 Artifact 독립 QA NOT_RUN at patch preparation. DBG37 NOT_PASS; DBG38 HOLD. WSL2/private/main HOLD.

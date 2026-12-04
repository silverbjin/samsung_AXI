# B1 전체 비교 영수증 확보 준비 (Owner 실행 필요)

- 최신 product HEAD bdae239935e601bf6bf61c408b55dad5acf14336, PR95 HEAD 3f12d5810865985dd2ff6ed35e1c1d688a0f265b. 기존 B1 archive run root 재조회: full receipt 없음. CI 3/3 Artifact JOIN 및 runtime equivalence 성공 계승. 이전 원격 full receipt 수집 차단을 재시도/우회하지 않음.
- 신규 고정 PIN Owner 원샷 실행기 scripts/smartdish_qw_p3_b1_capture_full_receipt.sh (Git blob 06b0a02317928d9b6aadb4c7ccc882fd1481a273). 원본 tar/sidecar 변경 없음, 기존 lock, reviewer Git archive 임시 디렉터리, 실제 reviewer JSON, 단일 arm 비교 계약 및 prior exact RTF/route/ECM/transfer 검증, SHA256SUMS 및 capture manifest, 새 sibling directory 보존. 이미 존재하는 영수증 재사용. BAAB 판정이나 product acceptance 수행하지 않음.
- 사용자가 일반 WSL2 터미널에서 실행해야 함. 새 시뮬레이션, 기존 성공 unit test 반복, 비용/권한 변경 없음. 스크립트는 아직 실제 WSL2 실행 검증 전이며 계약 검사에서 불일치 발생 시 fail closed. 완료 영수증은 기존 승인 read-only root의 sibling directory에서 조회 가능. 실제 로컬 결과 확보 후 J05/J06. B1 Claim HOLD, joined_arms 0, A1 미실행, shutdown RED 및 product HOLD 유지.

# ARCH-G02-03 RED 원인 분석 및 최소 수정

- Source: 8386482c96b3d11a7f5d9fcbd40bb0737ef6d831
- CI: 46364188649 / job 141665943489 / Artifact 15351701410
- 실제 ZIP SHA256: 8f83f54ebe85aacbca114a03438823b472ca7b555b4adc26826cd070bdb8cc68 (직접 다운로드, 재계산 일치)
- 최초 실패: ARCH_DDS_WAIT:OLD_RAW. ready.json 존재, snapshot의 latest={}, fault_counts={}, raw_tf={}, current=null. TF 검사 이전이다. 정확한 패킷 유실 원인은 이 증거로 확정 불가.
- 수정 가설: graph discovery count 직후 단발 best-effort 전달은 수신을 보증하지 않는다. 시험용 원본 헤더를 고정한 10Hz bounded periodic publisher와 수신 확인을 도입하고 callback 및 unmatched header count를 기록한다. 동일 헤더 중복은 기존 로직에서 무시되므로 freshness를 갱신하지 않는다. 기존 5초 시험 deadline, 0.5초 freshness 및 live guard 유지.
- 범위: synthetic DDS fixture만. 실제 사용자 실패 TF 원인 또는 제품 안전 동등성의 증거가 아니다. 후속 CI 전 PASS 금지.

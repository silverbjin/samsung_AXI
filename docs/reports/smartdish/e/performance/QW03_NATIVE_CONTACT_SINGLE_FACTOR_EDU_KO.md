# QW03 — Native Contact 단일 요인 제품 후보
기존 QW02 GUI 종료 검수 차단을 보조 경로에 보존. 현재 주 개발 경로를 QW03~06으로 전환한다. RTF 목표 80% 및 모든 물리/안전/증거 기준 유지.
기존 D 실제 CDR 재생 261439건, typed 65.907078초/native 4.127316초(93.74% CPU 감소); 실제 DDS 격리 21.28% 감소. 기존 51-topic native spool 및 offline TF 경로 재사용. 새 제품 RTF 수치 아님.
발견: 기존 native Contact 활성화 시 retry_original_pairs까지 동시에 true로 변경. QW02 Owner typed baseline의 false와 비교할 때 혼입. Owner native manifest registration_retry=DISABLED로 고정; CI legacy BOUNDED_ORIGINAL_V1 유지. Safety process는 디코더 존재 대신 검증한 manifest 정책 사용. 기존 독립 reviewer가 manifest policy를 재현한다. Owner flag는 기존 명시적 OFF opt-in, 기본 비활성 및 기존 위임 실행기 제한 보존. 별도 ROS publisher, QoS, 증거 샘플링, safety threshold 변경 없음. 실제 Owner 및 새 후보 CI는 아직 미실행. 단위 검수와 기존 DDS negative fixture를 순차 오케스트레이터에서 검증할 예정.

# P4 — 목표 중심 첫 단일 변경 후보

사용자 P3 동결/P4 승인. P3 formal HOLD 및 3/4 strict JOIN/실패 원본 유지. 실제 기존 P3 resource/probe read-only 재분석 1.36s, perf hash 및 resource identity 확인. 관측 CPU초/sim초 B1 29.4335, A1 18.4247, A2 18.0210, B2 initial nonjoin 31.8728; coverage 99% 이상. Python/Ruby wall CPU rate도 비슷한 수준으로, 인과적 함수별 solver 병목 귀속 불가. 기존 Native Contact/ECM 자료구조 최적화 재개발 금지. P2 pose transport subthreshold 및 probe drift HOLD 유지.

P4-01 Native Contact adapter: C++ ABI/해시와 검증, 정확한 순서·중복·UTF-8/원본 CDR, source drift/first fault/header/counters 유지. projected path에 (sec,ns,pairs) 직접 소비, 기존 decode() 호환 API 유지. Typed path 동일 공통 상태 판정 사용. 단일 요인 외 파라미터, safety gate, 640x480, 모든 센서, dynamic dishes, RTF80, ECM 종료 RED 변경 없음. 신규 test module 4 cases, 실제 native spool parity CPU replay 필요. 후보 CI 요청, 아직 PASS 또는 개선 RTF 주장 금지. 변경이 효과 미미하면 추가 인프라 개발 없이 동결하고 기존 후보 평가. Native CI 및 동일 조건 loaded matched regression 전 제품 인수 아님. PR95/main unchanged.

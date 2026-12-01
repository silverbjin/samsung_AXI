# RTF04 — Native DDS spool 실제 WSL2 검수

- 후보: d3475f36df8bd678c70b0db10054ecf88b0acd4f; CI 46628787792 PASS; SentinelX job_66276870f17c exit 0.
- 격리 DDS ABBA: 매회 3,379행, 4/4 정확 일치, drop 0. 중앙값 CPU/행 Python 548883.84 ns → C++ 206597.24 ns (62.36% 감소). 시험용 Clock/Contact 경로이며 전체 제품 개선율이 아니다.
- 전체 원본 replay: 407,210행, canonical logical 640351439 bytes, SHA 7cfe83023be12f678a30a23071c0e09e3f41f640bb1f112a147d51ac003f4640 정확 일치. spool 453669104 bytes; canonical gzip 134253397 bytes; 후처리 8.87초. 원본 유지.
- 제품 적용 전 51-topic manifest 및 QoS, startup receipt, child shutdown, 400MB TAR member 제한, bounded disk와 독립 QA 검증 필요. 현재 prototype은 domain 227에만 허용하며 제품 실행에는 연결하지 않았다.
- 다음: 원본 TF edge 재생 진단, TF 격리 executor 후보와 제품 recorder 통합. 목표 ACTIVE, AI ON HOLD, 안전 임계값 변경 없음.

# RTF06 TF ingress 후보 실제 DDS 결과

- 정확한 소스 84cd1b48671256c511a813dab2935f5059484f43를 Owner WSL2 임시 checkout에서 실행. domain 228, LOCALHOST, 로봇 및 모션 없음.
- 결과 PASS_REAL_DDS_EXACT_TF; caller spin=False; exact stamp 10.5s; static late join, future/missing frame rejection, thread joined, error null; exit 0, 2.74초.
- 제품 기본 경로는 변경하지 않았다. 제품 통합 시 기존 TF QoS/정확 시각/실시간 pending gate 유지, 오류 및 종료 검증 필요.
- RTF04와 RTF06 후보의 제품 통합 및 동일 조건 실제 OFF 성능 검증 전 목표 PASS 금지.

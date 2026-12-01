# RTF06 격리 TF 수신 후보

기존 Jazzy TransformListener 자체를 전용 node/SingleThreadedExecutor에 배치한다. QoS 및 stamp 처리 그대로 유지. 제품 기본 경로 미변경. 격리 domain 228에서 caller spin 없이 정확한 TF 및 late-join static, future/missing rejection 검증. 실제 제품 통합 및 안전 회귀는 별도 단계.

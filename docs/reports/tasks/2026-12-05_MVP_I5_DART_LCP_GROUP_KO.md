# I5 — 실제 DART 그룹 차원 및 LCP 알고리즘 비용 분석

- PIN 54b308fb5698b8ede41e0f62f3880a46d627fc3f, SentinelX script_job_4951de90137b4fad9ba255a10cebd79a, reviewer script_job_f19fa16b38ac473eab3b075175b5f64a. 제품 형상 archive, 기존 DART/physics plugin, 로봇/식기 물리 계약 유지. 격리 headless stationary, 2 arms × 2000 steps. 새 제품 주행 없음.

| 후반 1000 step 평균 | Empty | Loaded |
|---|---:|---:|
| 그룹 수 | 1 | 1 |
| 제약조건 수 | 8 | 32.55 |
| LCP 차원 | 20 | 93.65 (최대 95) |
| 그룹 CPU μs | 48.000 | 434.631 |
| Dantzig CPU μs | 6.869 | 139.571 |
| 그룹−Dantzig/PGS CPU μs | 41.131 | 295.060 |
| Dantzig 실패/PGS 호출 | 0/0 | 0/0 |

그룹 CPU 증가 386.631 μs 중 실제 LCP 함수(Dantzig) 증가 132.702 μs (34.32%), 그룹 내부 그 외 증가 253.929 μs (65.68%). 제약조건 행렬 구성/충격량 준비·적용 등은 원인 후보이며 각각의 직접 귀속은 아직 미측정. settled 그룹 수 증가 또는 PGS fallback 가설은 이 진단 범위에서 기각. warmup B에서 2그룹 1step은 보존. 최초 reviewer의 전 구간 단일 그룹 가정은 잘못되어 기존 원본으로 재검수했으며 신규 simulation 없음. 행렬 차원 4.68배. Solver 교체, contact max 설정 변경, 형상 단순화 없음. 적재 물리 HOLD (기존 direct support 1000/0/0) 유지, CPU>wall 87/1000 loaded rows로 WSL2 clock 주의 유지. 원본 추적 및 그룹/LCP 중첩, 차원과 반환 결과 독립 재검수. 정식 BAAB/제품 RTF PASS 아님.

다음: 행렬 구성/impulse 함수 경계 식별, 실제 제품의 전체 서버 비용 예산과 비교. 기존 전체 경로 47.53%, TO_RETURN 35.28%, 2.168ms/step server main CPU 관측. 격리 World ~0.565ms로 전부 제거해도 제품 목표 달성 보장 불가. 제품 계약 보존과 직접 측정 기반 최적화 우선. [증거 JSON](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_dart_lcp_group.json).

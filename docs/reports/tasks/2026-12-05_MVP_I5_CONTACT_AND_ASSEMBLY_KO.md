# I5 — 실제 Contact 구독자 및 LCP 준비/풀이/후처리 직접 분석

## 실험 계약
- 원본 I3 archive 검증, 제품 형상/물리/Contact 센서 유지, 격리 headless stationary. GUI/LiDAR render와 전체 ROS stack 제외. 제품 변경/주행 없음. 기존 정식 BAAB HOLD 및 direct support HOLD 보존.
- Contact A(no bridge)-B(원본 28개 Contact Bridge + 2개 raw ROS 구독)-B-A, 각 4000 Step, 후반 2000 평균. 실제 SentinelX job_8aaf78a80abe; 독립 script_job_aa65fd11bd6a462db3bf9a98668fe350; 최초 compile job_1e4e5de3d773 실패는 RAW 삽입 범위를 DART World까지 넓힌 구현 오류이며, 해당 범위만 수정(실제 sim 없음). 원본 Bridge YAML index와 추출 설정 일치.
- LCP A/B 각 2000 Step, 후반 1000 평균. 실제 job_6efa3761213e, 독립 script_job_bd14b23520114633b4c5b91e22e86945. LCP base script와 assembly wrapper 각각 SHA 보존.

## Contact

| CPU μs/step | no bridge | bridge | delta |
|---|---:|---:|---:|
| Contact::PostUpdate | 31.240 | 69.522 | 38.282 |
| ContactSensor::Publish | 11.955 | 50.290 | 38.335 |
| Transport Publisher::Publish | 4.335 | 42.265 | 37.930 |
| Protobuf SerializeToArray/String 포함 시간 | 0 | 4.661 | 4.661 |

Contact::PostUpdate RAW wall 32.120→72.318 μs (+40.198). CPU>RAW 0/8000 settled. MONOTONIC 대비 RAW 비율 차이 존재, 시간 계통 주의. 28 sensor calls / 2 transport calls per step, 연결 시 2 serialization calls/step. 발행/직렬화 반환 실패 0, actual ROS raw CDR: c000 4000, c025 3989 in both B arms, 11개 차이는 연결 준비/수신 종료/전송 손실 중 어느 것인지 timestamp JOIN 미실시이므로 결론 내리지 않음. 현재 50Hz SDF 설정에도 nonempty 2 topics 1000Hz simulated 호출; 안전·STOP·물리·원본 센서 계약 변경 금지. PostUpdate 별도 thread, CPU 절감을 전체 route wall 절감으로 간주 금지. Transport 내부 기타 처리 증가 약 33.269μs, 단순 Protobuf 최적화 낮은 우선순위.

## LCP
| CPU μs/step | Empty | Loaded | delta |
|---|---:|---:|---:|
| Group entry→LCP entry (준비) | 41.608 | 286.165 | 244.557 |
| LCP (Dantzig) | 7.222 | 140.548 | 133.325 |
| LCP return→group return (후처리) | 1.888 | 7.651 | 5.763 |
| Group total | 50.718 | 434.364 | 383.646 |

전처리 63.75% of delta. 단일 LCP/group, Dantzig failure/PGS 0, CPU·RAW 정확한 분할 합계 4000행 검증. Group CPU>RAW 0/2000 settled. RAW/MONO step ratio 1.0248/1.0348, clock caution 유지. 전처리는 행렬 조립, 제약 정보, 메모리 준비 등 포함 경계이며 각 함수별 귀속은 아님. 제품 물리 변경이나 solver 교체는 하지 않음.

## 개발 방향
기존 실제 TO_RETURN 2.835ms/step, server main CPU 2.168ms/step, RTF 35.28%, 전체 47.53%. 현재 격리 Physics Update ~0.657ms/step 및 Contact Post +0.038ms CPU는 전체 제품 서버 비용을 설명하지 못한다. 격리 microbenchmark의 추가 세분화 우선순위를 낮춘다. 다음은 기존 owner runtime admission을 재사용한 GUI 실제 stationary full-server 계측(정지/동일 위치 적재 전후, 원본 안전 센서, Bridge, Owner, Recorder, ECM 유지), sim/RAW/CPU 증거 JOIN; 분리 가능한 server update/pose/contact/render/ECM 등 경계와 scheduler 대기 비용을 구분하고 실제 영향이 큰 최적화 하나만 후보 admission. 전체 route 재검수는 제품 후보 적용 후에만. 신규 GUI 인수는 NOT_RUN, 목표 RTF80 HOLD. 유료 AI API 호출 없음.

- [Contact evidence](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_contact_subscriber.json)
- [Assembly evidence](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_lcp_assembly.json)

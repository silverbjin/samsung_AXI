# R04 적재 물리 연산 최적화 — 단일 후보 선별 및 판정

## 결론
Bullet + Dantzig primary / PGS secondary 기존 구성 유지. PGS primary 후보는 실제 Owner 격리 Gazebo에서 정지 물리 screen PASS지만 성능 개선 없음. 신규 제품 런타임 적용/CI/전체 주행 없음. R01 RED, P05 HOLD, D04 HOLD, RTF80 미달 유지. R05 준비로 전이. 1ms step 유지, 변경은 별도 검토.

## 기존 증거 재사용
기존 ODE/Bullet 실제 matched 비교 solver loaded 1139.71→541.17us, physics 1914.30→1246.89us, 전체 RTF 47.54→53.77%. P02 현재 TO_RETURN 52.179%, 전체 62.379%, step 1.916ms, main CPU 1.324ms, 목표 1.25ms (실제 wall 약 666us/step 단축 필요). P02 세부 solver 함수별 비용은 미계측. 기존 ODE LCP assembly 증가분 63.75%를 현재 Bullet 절대 비용으로 사용 금지.

## 형상 검토
P02 원본 동적 식기 3개 SDF를 SHA256SUMS로 대조. 격리 fixture와 collision 및 inertia XML 동일. 각 단일 cylinder envelope radius .245m, length .037m, mass .22kg, mu/mu2 .65, visual 2개는 물리 collision이 아님. Bullet 정지 16 points = floor/wheel/caster 4 + tray→dish0→dish1→dish2 각 4. 단순 중복 제거 근거 없음. global max contacts 10000은 실제 평균 16에 비해 비구속적; 하향은 충돌 누락 위험. 형상 축소, 마찰/질량 변경, 동적 식기 고정 제외.

## 신규 단일 후보
기존 actual DART 6.13.2의 Dantzig primary/PGS secondary 객체를 그대로 교환. PGS 기존 option max iterations30, delta1e-6, relative .001, random=false. Dantzig fallback 유지. 기존 archive fixture 및 동일 normalized scene, 3000 steps, 후반 1500, contact 10-step 150 samples. 실제 WSL2 실행 script_job_f630c6a6647a4982b9fb605fd1cd10cb, independent review script_job_4b55f205f89f42219aa749ea576af280. 기존 성공 baseline 재실행하지 않음.

| 항목 | 기존 Bullet/Dantzig | 후보 Bullet/PGS |
|---|---:|---:|
| Solver CPU us/step | 177.405 | 211.605 |
| World CPU us/step | 208.250 | 242.041 |
| Solver median us | 172.504 | 207.536 |
| Solver p95 us | 202.870 | 233.528 |
| Contact points mean | 16 | 16 |
| sampled connected support | 150/150 | 150/150 |

PGS solver order 실제 적용 확인, exit0, 원본 trace/ECM 재분석과 SHA 대조. Solver CPU 관측 +19.28%, World CPU +16.22%. 기존 baseline과 동일 정규화 scene이나 동시 paired A/B가 아니고 probe/compile flags 차이가 있어 인과적 저하 확정 아님. primary/fallback 호출 수·수렴 잔차 미측정. 성능 향상 입증 실패이며 추가 같은 후보 주행을 정당화하지 않음. 정지 샘플은 formal every-step moving physics 또는 실제 RTF가 아님. 제품 기본 설정 변경 금지.

## 다음 작업
R05 Owner Runtime/Bridge의 실제 기능 의존성 및 P02 원본 CPU 비용 우선 분석. 기존 P03/P04/G03/ECM/D07 반복 금지. 1ms 계약에서 목표 미달 지속 시 step 변경의 제어·센서·물리 동등성 별도 검토; 승인 전 제품 적용 금지. 이후 신규 후보의 R01 startup gate, 실제 전체 route 및 independent join. 현재 RTF80/Owner acceptance HOLD.

Evidence: docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_r04_loaded_physics_selection_20261206.json, docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_r04_pgs_screen_receipt_20261206.json.

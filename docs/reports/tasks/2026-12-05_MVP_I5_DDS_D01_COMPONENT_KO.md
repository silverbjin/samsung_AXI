# D01 실제 제품 DDS 경계 계측 — 컴포넌트 검수

## 목적 및 설계
D00 원본의 Clock 31건, STOP Odom 4건 DDS 이벤트와 소비 지연을 구분한다. 기존 안전 경로와 QoS, 256 큐, MPPI1500, LOCALHOST, Native ingress 및 물리 설정을 유지한다. Publisher → DDS → Executor → Callback → FIFO → Owner → STOP. 기존 수신기만 계측하고 신규 DDS Participant/구독을 추가하지 않는다.

## 구현
최초 loss 콜백 monotonic, RMW count, fault 이후 폐기량, overflow와 FIFO accounting을 분리했다. D01 진단용으로 Jazzy private _take_subscription을 그대로 위임하며 호출 전후를 계측한다. 이는 wire arrival 자체가 아니다. 메시지 정보는 설치 API가 제공하는 raw timestamp 및 publication sequence만 기록하며 GID와 reception sequence는 미지원이다. Graph GID/QoS는 discovered offered/requested 정보이며 pairwise 협상 증명은 아니다. INIT, PRE_ARM, TERMINAL 최대 3회 snapshot, /proc thread schedstat, CPU pressure 및 비용 기록. 수신 sample 1/32 최대 128개. C++ native binary는 변경하지 않았다. 기존 raw log 활용; native /clock 및 /scan 개별 Take/RTPS writer identity, 실제 전체 Publisher 원본 대비 JOIN은 아직 미확정이다.

## 결과
Owner 실제 WSL2 11/11 단위·회귀, 격리 Jazzy API 3/3 take=callback=received, loss 0, unmatched 0, matched 1. graph probe 9.277985ms wall, 8.914421ms CPU (격리 측정, 실제 RTF 효과 아님). CI 47508862511 및 47508862482 success. Owner에서 3개 zip 원본 SHA256 일치 확인. 상세 receipt: docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_dds_d01_component.json.

## 다음 단계
D01 신규 승인 경로는 D00 종료 receipt 및 현재 exact-source admission CI 증거를 모두 요구한다. 실제 기존 LOCALHOST Bullet 환경에서 최초 장애를 계측한다. 기존 성공 조건은 그대로 유지한다. 변경 근거 없는 QoS/SHM/queue 조정 또는 반복 CDR 재생 금지. ROOT_CAUSE_UNPROVEN, 제품 인수 HOLD, 물리 HOLD. 실제 제품 검수 전까지 mitigation 또는 RTF 개선 판정 금지.

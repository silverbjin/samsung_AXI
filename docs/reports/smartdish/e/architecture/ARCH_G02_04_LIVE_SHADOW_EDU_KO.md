# ARCH-G02-04 — 실제 제품 shadow 연결 (실행 전)

## WHAT / WHY / AS-IS
독립 DDS 수집기와 Pose/TF 관측기는 기존 fixture 검수에서만 실행됐다. 실제 제품과 같은 ROS graph에서 관측 부하 및 원본 수신을 확인해야 한다.

## PROBLEM / EVIDENCE / ROOT CAUSE
기존 Owner RED의 오래된 pose queue failure와 최신 pose 수신은 분리되어야 한다. 정확한 누락 TF edge와 실제 부하의 원인은 미확정이다. 기존 G02-03 DDS PASS는 합성 fixture이지 실제 제품 증거가 아니다.

## TO-BE / HOW
```mermaid
flowchart LR
  G[Actual Gazebo and ROS graph] --> A[Existing live guard and ProductRuntime]
  G --> R[Separate raw DDS process]
  G --> T[Separate latest TF process]
  A --> B[Existing physical QA]
  R --> Q[Independent shadow review]
  T --> Q
```
CI synthetic baseline을 이용한 **G02 진단**으로만 opt-in. 별도 process, 원본 CDR, 4개 pose, contact, scan/odom/clock/TF/collection. 기록기 및 TF process는 control publisher 없음. 기존 안전 및 motion timeout 불변. 별도 evidence child 장애는 QA FAIL, 기존 control exception 변경 없음.

## TEST / RESULT / LIMITATION / LESSON
실제 CI 1회와 기존 B QA 및 별도 shadow integrity 검수 예정. 현재 결과 NOT_RUN, safety equivalence NOT_PROVEN. 비정상 종료의 원본 archive를 보존한다. 이번 실험은 G03/G04 제품 순서의 대체가 아니다. DDS 수신 건수는 publisher 전체 전송 무손실의 증거가 아니며 독립 safety 기능과 구분한다.

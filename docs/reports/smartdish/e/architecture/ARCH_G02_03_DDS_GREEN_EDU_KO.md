# ARCH-G02-03 — DDS 집중 검수 결과 (RED → GREEN)

## WHAT / WHY
독립 ROS 2 TF 관측기의 과거 stamp 결합 실패와 최신 stamp 결합 상태를 구분한다. 실제 Nav2/Gazebo가 아닌 Jazzy DDS synthetic fixture 검수이다.

## RED / ROOT CAUSE
Run 46364188649, artifact 15351701410. OLD_RAW 단계에서 실패. ZIP SHA-256 재계산 일치(8f83f54ebe85aacbca114a03438823b472ca7b555b4adc26826cd070bdb8cc68). snapshot의 latest, raw_tf, fault_counts 모두 비어 있었다. 단발 best-effort fixture 발행이 수신 보증을 하지 않는 구조가 수정 가설이다. 정확한 유실 메커니즘 및 실제 Owner TF 지연 원인은 확정되지 않았다.

## HOW / TEST
Source b068625d097e605f0d4515c82b10540108f92aef. 시험 발행을 원본 stamp 유지 bounded 10Hz 발행과 확인으로 변경, 수신 콜백/미일치 헤더 수 계측. 중복 stamp는 freshness 갱신 금지. 5초 시험 제한 및 0.5초 freshness 유지. 실제 live 제어 guard 변경 없음.

## RESULT
- Run 46364587542 / Job 141667203936: success
- Artifact 15351926347 / SHA-256 9c21bfd645048c564c28c37924d31a5a901ba6816827c04fac92b2fd2661c23d: 직접 다운로드/재계산 일치, source_sha.txt와 result.json 일치.
- 과거 Pose stamp 80250000000 ns: age 647.370 ms, exact TF unavailable.
- 최신 Pose stamp 80450000000 ns: age 80.965 ms, exact TF available.
- odom→base_footprint 누락 검출, 0 stamp 거부 성공.

## LIMITATION / LESSON
DDS 실전송 synthetic fixture에서만 성립. 물리 주행, Nav2 Goal, 정지/충돌/식기/QA, 실제 사용자 TF 원인, 관측기 장애 중 안전 동등성 미검수. 동등성을 입증하기 전 기존 live guard를 제거하거나 실패를 허용하지 않는다. G02 전체 HOLD. G03~G05 NOT_RUN, G06 HOLD, main 병합 금지. 다음 작업은 기존 제품 session의 실제 입력으로 read-only shadow 검증 및 실행 경계 회귀이다.

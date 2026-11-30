# G02-05-05 actual DDS request/receipt and late Action acceptance fixture
실제 Jazzy DDS sensor/CM service와 요청/영수증 reliable String, 실제 rclpy ActionServer/Client 및 기존 NavigationBoundary를 격리 domain에 연결. 정상 빈 트레이/적재, 만료·누락·다른 요청 영수증의 발송 차단, pending 상태의 관측 만료 후 실제 늦은 UUID 수락·정확 취소 및 DDS Odom 정지 검수. 실제 제품 topic/action과 분리, 속도 명령 발행 0. 센서와 서버는 fixture, 실제 Gazebo나 물리 검수 아님. 기존 제품 코드 변경 없음. CI 결과 미확정.

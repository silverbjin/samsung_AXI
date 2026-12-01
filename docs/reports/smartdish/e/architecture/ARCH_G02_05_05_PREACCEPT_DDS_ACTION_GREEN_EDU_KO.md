# G02-05-05 실제 DDS 요청 준비 및 늦은 Goal 수락 검수 GREEN
## WHAT / WHY / AS-IS
기존 L0 계약과 실제 observer loss Gazebo GREEN 유지. 수락 전에는 실제 UUID가 없으므로 Request/leg/loaded IDs로만 관측 영수증 검증 필요. 실제 Jazzy DDS와 기존 NavigationBoundary를 격리 ActionServer에 연결.
## HOW / TEST
Source 4ad198ec51d1f88a84adec4858bcbbd2ce5547f2; Run46389245888 Job141747260371 SUCCESS. Artifact15363140443 ZIP SHA256 8b832fb5cb00c7ccc12d10de968a94e239b80d6faab1c937346b955cc09120b9, 내부 29개 SHA256SUMS 직접 검증. 실제 reliable DDS request/receipt, sensor callbacks, CM service, actual rclpy ActionClient/Server. 정상 빈 트레이 및 적재 2개, 만료/누락/다른 request 3개 no-send, 늦은 수락 1개 CANCELED.
## RESULT
| Case | UUID / result | Raw zero dwell |
|---|---|---|
| normal_empty | 302785ab70bc450386df0f992e17674f SUCCEEDED | 1.301987635s /33 |
| normal_loaded | 32eb93004f3747c3bbd660d5e55b9142 SUCCEEDED | 1.308354236s /33 |
| stale_before_send | no Goal | N/A |
| missing_receipt | no Goal | N/A |
| wrong_request | no Goal | N/A |
| late_accept | 28b87c2d1224474499a310011202215f CANCELED | 1.336285988s /34 |
Late actual fixture send 151517373012ns, sticky PREPARE_PENDING_ACCEPT_OBSERVATION_EXPIRED 151760312957ns, server actual acceptance 151761987353ns, parent actual accepted 151801466954ns, exact server cancel request 151803370642ns, parent terminal 151842784777ns, stop_verified153219633994ns. Actual one exact cancel ACK, no further action. Three blocked cases had zero server Goal requests. All cases velocity messages 0.
## LIMITATION / LESSON
Actual transport and action protocol, fixture sensors/server/zero odom only, not physical movement or production safety child integration. No authority transfer or safety threshold change. Pending refresh protocol, pre-accept contact observation, actual UUID transition in production child and physical proof remain. Existing G02-05-04 actual Gazebo child-loss PASS preserved. Main/Owner L3 HOLD.

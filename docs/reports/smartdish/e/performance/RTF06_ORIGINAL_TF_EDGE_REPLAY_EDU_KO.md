# RTF06 — 실제 RED 원본 TF edge 재생

원본 TAR SHA256 1291dd7987d3d13c070c8f0865e7effd76803f4540b8a8234288776d44fc1f8b; canonical raw 407210행 SHA256 7cfe83023be12f678a30a23071c0e09e3f41f640bb1f112a147d51ac003f4640. 실제 Owner Jazzy TF2 Buffer에 /tf, /tf_static 원본 CDR을 수신 순서대로 넣고 각 TF CDR SHA 검증.

- Pending pose stamp 169.750s, receive 21994536626181 ns, fault 21995037938524 ns: 501.312343ms.
- map→odom 최초 관측 조회 가능 21994540340071 ns, odom→base_footprint 및 map→base_footprint 21994542671201 ns: pose 수신 후 6.045020ms.
- fault 시점 재생 buffer에서 세 edge 모두 exact-time 조회 가능. 당시 odom→base_footprint 최신 stamp 169.920s, map→odom 170.900s.
- independent Recorder의 수신/재생 결과이며 main Witness buffer의 실제 callback 시각을 증명하지 않는다. source TF 부재보다는 main ingress/dispatch 지연 가능성이 크다. stamp-only 캐시는 금지한다. 다음 후보는 전용 TF executor, 기존 exact stamp, QoS, freshness, 0.5s pending gate 유지.
- receipt SHA256 5cbe6fc46c5a497567a68c3a940d8ce08bf767fba3f602b7a248a96ddbea713c. Owner 원본 유지, 모션 실행 없음.

# ARCH-G04 최종 실제 Synthetic AI ON 검수 PASS (2026-12-01 KST)

## WHAT / EVIDENCE
기능 PIN 57fecd5a055db4c3e8cc410ecea3c49be6a41abd, [Run46450821263](https://github.com/silverbjin/samsung_AXI/actions/runs/46450821263) attempt1, actual-on Job141961252902 및 independent-on-qa Job141976889707 SUCCESS. completion SUCCESS, ai-repair SKIPPED. 실제 ZIP15395662556 SHA256 47413b6cc36ea9be1f59ad71686cb06e86a6a36551cd3617f478e0c8df7d0f23, TAR f5af6809deeacf7df81333bd632df1d006ecbfdc2abe60ceef4a3870978ad30f, SHA256SUMS 144개 직접 전수 확인(목록·해시·CRC). QA ZIP15395024580 SHA256 c3afbea4685dfb9ed986a99f1271c906f6a408957d17ef2dc0a59c5d788b94d3, completion ZIP15396681637 SHA256 5ea3be12f1deeba51661c09c55701ee7f2caaf4a0623262feb21bc949c3bc0a2 직접 확인. QA 원본 JSON 4개 해시는 상태 원장 g04_final.qa_artifact에 기록. 원본 OFF/ON pair gate G03_G04_COMMON_MODE_REGRESSION_PASS, 공통 inputs/19 installed modules/package manifest/7 resolved hashes/20 static files+world semantic manifest 동일성 실제 검수. 원래 OFF Shadow FAIL 보존.
## RESULT
|구간|Goal|raw stop(s)|최소 clearance(m)|최대 registration(m)|ECM samples|
|---|---|---:|---:|---:|---:|
|TO_TABLE|SUCCEEDED|1.316707830|0.297125411|0.019524012|44028|
|TO_RETURN|SUCCEEDED|1.313590021|0.392901966|0.022321130|67130|
|TO_HOME|SUCCEEDED|1.310522927|0.365871802|0.027676995|51810|
LOAD 13.824122220s / UNLOAD 10.168203432s, IDs159/164/169 유지, 대기 10.095280212/5.063703888s. 3개 실제 Goal UUID, 직접 velocity command 0, raw stop callback9253, raw DDS488818, Shadow history8466/heartbeat3721/identity9. B strict PASS, raw OBSERVATION_INTEGRITY_PASS, nominal shadow PASS. TO_RETURN/TO_HOME 실제 handoff receipt 존재(원본 idle seq2466/6334, original pair hash/ACK 검수), 후보 faults 0. 신선 RGB SHA903ad35861e82e45c8ae63ba42ad4242f8566266f3f9cdb59a062f75cc633c92, 실제 synthetic ResNet18 checkpoint SHA8d9b0eb4933a6c7f186c192e0612a02974dce3f7aeca7b90e33821151e5cbd79, UNSTABLE 0.7500000596046448, capture/inference/staff_test_approve 각각 1회, UI COMPLETED. Lifecycle ACK3/3, 21 child audited, supervisor/cleanup clean. 기존 Guard 유지.
## WHY / LIMITATION
이전 AMCL startup RED는 원본 FAIL 그대로. 이번 실제 GREEN에서 AMCL recovery 상태 NOT_NEEDED, request 0: 수정 후보의 L0 6/6 및 실제 DDS fixture transport PASS는 보유하나 실제 AMCL 실패를 no-motion 요청으로 해소한 증거는 아님. 원인 확정/복구 성공으로 과장 금지. Synthetic 모델은 private C 모델 품질/일반 제품 승인 아님. 독립 Safety 권한 미채택, safety_equivalence NOT_PROVEN, 기존 Guard 권한 유지. Owner L3 NOT_RUN. G04 완료는 해당 공통 실제 nominal 범위. 유료 API 0, 추가 Copilot 호출0.
## NEXT
G05 기존 원본 집계와 legacy 적합 smoke. Owner OFF 실행기 공백을 별도 보완한 뒤 immutable release PIN 확정. G03/G04 실제 물리 재실행 없음(필요한 새 영향 경계 제외). G06 Owner 수동 인수 및 main 승인 보류.

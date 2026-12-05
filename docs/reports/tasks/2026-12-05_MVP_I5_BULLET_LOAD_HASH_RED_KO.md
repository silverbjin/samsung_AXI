# I5 Bullet LOAD 무결성 통합 결함

실제 재검수 20261205T084343Z-306030: DDS ingress 114448 received/committed, QoS events 0, TO_TABLE SUCCEEDED 및 STOP 검증 완료. Native RTF TO_TABLE 61.274% (ODE 62.481%; 적재 비교 아님). UI E_UI_EXIT:1은 LOAD 실패 후 SAFE_HOLD의 결과.

독립 검수 script_job_8f5fed5e64ba4bdd99a88106d6695795: 원본 archive SHA 6b0f3336e207e6d280d7f4fb67889cfc86bb9fc2868249ce7802a9e597397c29. world.manifest.json의 world_sha256은 Bullet overlay 이전 값 7a74fac759fa04b643baf8f61c1520ce7627ed01a1a7327ce27b10a13be84612; 실제 world.sdf는 a5c1cba4ce685700f12512c706edfa740760e928aed9507a13a2b1a4b749b2f2. overlay receipt의 before/after와 정확히 일치한다. LOAD 원장은 SOURCE_FIXTURE_HASH_MISMATCH, FAILED, locked, entity_ids=[]; 해당 transfer 서비스 기록은 scene/info 1회, remove/create 0회. 기존 무결성 보호가 정상 동작했다.

수정: 승인된 Bullet overlay를 적용하기 전에 instrument가 작성한 manifest와 메모리 scene 및 원본 파일 해시의 일치를 확인하고, 오직 physics 태그만 변경한 것을 검증한 뒤 새로운 world hash를 scene/manifest 양쪽에 기록한다. 기존 LOAD의 SHA 검사, fixture identity, STOP 및 safety는 변경하지 않는다. 동일 설정 반복은 종료했으며 이번에는 특정 결함 수정 후 새 PIN 검수만 허용한다.

[Evidence](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_bullet_load_hash_red.json)

# MVP U04 — G01 신규 scope의 읽기 전용 연결 (Cycle 1)

- 제품 a8fb587bc1bc777ca82f187ee1ea3de0da0a774e, controller parent 9c192b1435deb0896c08d78445d7a1d977140116. 기존 P3 scope/repair registry/PLAN next는 보존. 독립 MVP registry는 activation=false, dispatch/repair=false. G01만 실제 등록된 component workflow, G02~G07 pending.
- 제품 G01 actual CI 47243055360 / job 144738338442 / attempt 1 / artifact 15791564056. ZIP 직접 회수: SHA256 f4805ce742abbdc15b34573f62d92acfbfc9a5844a5749d5cf38d45ccfa05a56 (API 일치), CRC PASS, result.json SHA256 6a64aee429e94bb256150ec0805f72da6e32704c1b487efce57d9e3c49a69ca6. QW02 5, QW08 6, MVP 신규 5, QW08 재발견 6 = unique 16, total 22. No preissued claim: direct component JOIN only. ACK=false, actual event-driven cycles=0, AI repair=0.
- 신규 adapter는 기존 read_api/decode/canonical/sha/stamp 재사용, 최신 ref CAS 읽기, 원장 보호 상태, active CI/job/lock, 별도 scope/event identity/claim/attempt, stale/duplicate/conflict, 독립 raw hash 비교를 구현. 입력의 trusted raw integrity는 독립 수집자가 확인해야 함. G02~G07 실제 등록 및 claim 발행, durable spool/ACK, worker/relay 연결과 실제 Local terminal은 미완료.
- 기존 QW P3를 사칭하거나 repair allowlist를 확장하지 않음. 새 workflow는 read-only standard hosted CI 컴포넌트 검수만. 비용 정책 변경/새 PAT/Copilot 호출 없음.
- NEXT: U04 adapter CI 원본 JOIN 및 G01 실제 신규 scope admission. 제품 개발과 병행. Product acceptance=false; activation=false; U07/U08/U09 기존 HOLD 보존.

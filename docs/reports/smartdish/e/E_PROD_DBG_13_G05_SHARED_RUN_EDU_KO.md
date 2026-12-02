# E-PROD-DBG-13 — G05 shared run and early-failure archive
## 원인
기존 wrapper는 다운로드 전 오류나 사용자 중단 시 수집기 자체가 없어도 archive 생성이 불가능, bootstrap/owner 서로 독립 run id, 동일 PIN의 과거 경로 혼합 가능. 
## 변경
Wrapper root/unique run id first, exact host and PIN, wrapper logs and early fallback atomic TAR/SHA, same run ID inherited by synthetic bootstrap/owner (legacy private immutable PIN unaffected), collision refused; nested TAR source/mode/run/host check. QA console captured after original owner TAR, included when emitted. Explicit missing reasons and archive status; no latest/glob/private weights. Exit code preserved separately. Terminal interruption only wrapper stable logs fallback; exact child token cleanup plus complete INT/TERM recovery still requires actual validation; no claim of signal-safe full child artifact recovery. Normal child finished with no receipt remains incomplete. L0 tests added for shared run/host. 
## 경계
Prior G01 actual build RED was fixed at adbc91f50b9e8678ac562ddf8bfbb273e39284c5. Actual session regression at that PIN in progress; no new user candidate. G02 and G04 separately pending.

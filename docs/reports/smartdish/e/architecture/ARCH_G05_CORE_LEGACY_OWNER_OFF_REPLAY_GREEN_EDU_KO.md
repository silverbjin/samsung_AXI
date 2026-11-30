# ARCH-G05 집중 검수 완료 및 Owner release 잔여 범위 (2026-12-01)

## 검수 판정

- Core aggregate: PASS, Run 46528999434 / Job 142237576230, Artifact 15431415331. Original OFF 126, ON 144 파일, independent B, pair manifest 검증.
- Legacy: PASS (실제 Gazebo 무주행 smoke 범위만), Run 46530022907 / Job 142241178490. Functional PIN 57fecd5a055db4c3e8cc410ecea3c49be6a41abd. Artifact 15430804193 SHA256 e81ebd601ec6e5b1735ba3a2d060df006d9305c3c12e51fb940f71932cf216a3; 다운로드 ZIP CRC 및 내부 12/12 SHA256 직접 확인. 원본 99/99 Git blob 동일. 새 SLAM/전체 미션 실행 없음. 기존 실패 Run 46528999434(Job 142237575847)는 checkout 이후 Git dubious ownership(128); 정확한 GITHUB_WORKSPACE safe.directory 적용으로 재검수 성공. 기존 광범위 Run 46529008045 CANCELLED 보존. Legacy smoke의 기존 SIGINT 종료 로그를 신규 제품 clean exit로 해석하지 않는다.
- Owner OFF 경계 L0 및 기존 모드: PASS, Run 46529707504 / Job 142240072782, 6 신규 + 20 기존 + 6 subtests. 동일 Run Job 142240073145: 원본 OFF/ON strict independent B replay 일치, CI 원본을 Owner OFF로 주장하는 경우 E_OFF_VERDICT_SCOPE로 거부. Artifact 15431605581 / 15429884140 다운로드 해시/CRC 직접 확인. 기존 공통 회귀 Run 46529707067 SUCCESS. 
- 현재 G05 = 부분 PASS / RELEASE HOLD, G06 = NOT_RUN.

## 미해결 경계 및 다음 작업

현재 Owner OFF/ON 실행기에는 실제 로컬 CI 전용 관측 구조와 별도의 명시적 WSL2 nominal shadow admission이 아직 없다. SessionShadow 및 안전 child의 CI-only 검증을 우회하거나 Owner를 CI로 위장해서는 안 된다. 로컬 전용 source/run/mode/consent admission, read-only recorder와 nominal shadow, 동일 공통 설치/설정 provenance, 봉인된 독립 raw/B/shadow QA 경로를 추가하고 영향 범위 집중 검수 후 최종 R1~R10 manifest 및 immutable release PIN을 확정한다. 실제 WSL2 GUI, private C, Owner 시각 인수는 G06 별도 검수다. 기존 안전 guard/timeout/QA 수치를 유지하며 독립 Shadow의 제어권은 부여하지 않는다. G04 AMCL fallback 실제 trigger 미발생 및 원래 실패 증거 보존. 추가 AI 호출/유료 API 없음; Copilot Free 제품 로그 수집 문제는 별도 미해결로 남는다. main 병합/Owner 실행 명령 발행하지 않음.

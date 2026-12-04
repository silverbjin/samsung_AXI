# SmartDish MVP — 비동기 병행 개발 및 중단 기준

사용자 확정 2026-12-04. RTF80 제품 우선 방침을 보완한다. CI/Local 실행 중 독립 가능한 소스 감사, 기존 해결 이력 조사, 후보 구현, 단위 검수 및 후속 준비를 병행한다. 실행 PIN·활성 브랜치와 관련 실행 원장은 JOIN까지 보존한다. 별도 준비 브랜치/고정 커밋에서 후보를 저장하고, 실제 종료 결과에 따라 차이를 검토해 필요한 변경만 non-force CAS 적용한다. 중복 실제 주행, 승인 전 적용, 전체 브랜치 무단 병합 금지.

중단 기준: 실제 사용자 권한/안전 승인 필요, 환경/도구/응답 한계, 독립 작업 부재 및 외부 결과에 전적 의존, RTF80 및 최종 인수 준비 완료. 중단 사유와 정확한 재개 PIN을 남긴다. CI 시작 자체는 종료 조건이 아니다. GitHub Actions와 기존 예약 Watchdog의 실행 범위 외 지속 백그라운드 작업을 가정하지 않는다. 오케스트레이터 신규 개발 동결. HISTORY_FIRST, 비용 0, 안전 계약, Local lock 및 1200초 유지.

## 첫 병행 작업
Active product PIN 5ce403f99daf6afc60e4ee18777ee064527b5a2b, Native OFF CI 47261093066. 준비 브랜치 feat/smartdish-mvp-ecm-screen-prep. ECM C++ Observer에 explicit detailed_ecm=false 옵션 및 instrument parameter, XML 구성 검수 5개 준비. 기본 출력 XML 그대로. Contact 시스템/센서/bridge, transport tap, Witness 및 STOP 유지. Runtime은 여전히 기본 detailed_ecm=true, strict ECM gate 불변. 전체 물리 QA 없는 reduced 후보에 ACCEPT verdict 금지. 제품 RTF 효과 미측정. 실제 CI JOIN 이후에만 별도 비인수 성능 screen admission과 실제 비교를 검토한다. 현재 준비 코드는 실행 경로에서 opt-out을 사용하지 않으며 제품 적용/주행 승인 아님.

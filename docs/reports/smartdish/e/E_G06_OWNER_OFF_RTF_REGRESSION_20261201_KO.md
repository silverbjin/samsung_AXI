# G06 Owner OFF — RTF 성능 회귀 분석 (2026-12-01)

## 실제 증거
- Source SHA `6841b481e7cbe2cc1afcc1cbada4e6d04c773c82`, run `20261201T004411Z-4415`, mode `off-test`, exit 1. HOME→T03 성공, 식기 3개 적재, TO_RETURN NAV_TIMEOUT / ABORTED / E_UI_EXIT:1. 인수 FAIL. GPU renderer D3D12 RTX 3060, accelerated yes; AI private/synthetic 모델 모두 미로딩.
- 원본 ZIP 135,560,084 bytes. Outer manifest SHA256 검증. QA TAR/console 미생성. /clock CDR 121,086건, 역행 0건. 수신 monotonic 기준 유효 RTF: 전체 30.4%, TO_TABLE 35.6%, TO_RETURN 25.8%, 적재 구간 40.2%. 기존 80–90%는 Owner 관측 기준이며 동일 조건 원본 수치 미확보. Gazebo world stats와 DDS 수신 유효 RTF는 구분.
- resource_samples 341개/406.56s: recorder 113.4%, TF 113.1% CPU (100%=논리 CPU 1개), cgroup 평균 11.94 코어 상당, CPU PSI some avg10 중앙값 25.1%, IO PSI 중앙값 0%. 원인 확정 아닌 유력 후보.
- raw DDS 334,206건, drop 0, 압축 전 JSONL 523,949,572 bytes. c000 121,080건/309.3MB, c025 66,107건/167.0MB; 두 접촉 토픽 약 90.9%. ECM 140,400 ticks, sim step 1ms. SDF contact update_rate 50Hz와 실제 토픽 수신 빈도 차이 조사 필요.

## 진단 패키지 조정
- `scripts/smartdish_g06_compact.py` commit `3d2c66f9c961f70a110762ffffa1608e7f65255e`. 로컬 실제 원본 ZIP 대상으로 py_compile 및 변환, 입력 manifest hash 검증, 출력 CRC/파일 hash 검증 완료. 결과 222,403 bytes (약 99.84% 축소), 선택 파일/파생 데이터 46개, 생략 TAR 멤버 87개, /clock 1초 bins 407개. 원본 파일 삭제/변경 없음. COMPACT_DIAGNOSTIC_NOT_ACCEPTANCE, 독립 QA 인수 증거 대체 금지.
- 기존 Owner runner 및 full evidence 생성 정책은 변경하지 않음. compact는 업로드 전용 후처리이며 RTF 자체 개선은 아님. 원격 CI 미실행, 기본 wrapper 연동 미완료.

## 다음 개발 지침
1. 같은 PC·GUI·GPU·world·Nav2 조건의 이전 OFF PIN `efedaf38aca421bcdd3056584483b9a85f00ba8b` 및 현재 PIN baseline을 비교. 두 SHA는 413 commits 차이, 비교 파일 목록 300개 한계로 완전 diff 미확보.
2. 안전 제어 및 fail-closed 불변. Shadow-only recorder와 TF observer 부하를 독립 변수로 격리하여 no-motion 및 안전 검수된 제한 주행에서 A/B. Gazebo native world stats와 /clock, CPU·GPU·thread·DDS topic rate·queue·contact를 동시 계측. 원인 분리 전 timeout 증가/physics step 완화 금지.
3. Contact stream 중복/발행율 및 raw serialization/compression, observer polling/TF 기록 최적화. 원본 보존·독립 QA 계약은 유지하고 계측 옵션별 의미 구분. RTF 회복과 미션 3구간 완료를 확인한 뒤 G06-01 인수 재개. G06 AI ON HOLD.

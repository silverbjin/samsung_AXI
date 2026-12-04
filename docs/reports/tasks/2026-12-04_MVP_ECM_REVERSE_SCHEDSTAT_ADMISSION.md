# ECM 역순 WSL2 스케줄러 계측 진단

- 기준 런타임 `846eb0055fb16d8eaebd6cbc913592fc24774e1e`의 Observer와 주행·안전 계약을 직접 계승합니다. 제품 HEAD `27f520b97687cd618673c90866365715a2e38a46`의 [원본 조사](../smartdish/e/performance/MVP_ECM_INTEGRATED_ROUTE_REVERSAL_REVIEW_KO.md)를 판단 근거로 사용합니다.
- 별도 진단 릴리스에서 B_OFF 접수 후 A_ON을 허용합니다. A_ON은 같은 PIN의 OFF 원본과 접수 영수증이 필요합니다. 두 arm을 같은 WSL 세션에서 직렬 실행하고 기존 lock·사전 동의·원본 심사를 사용합니다.
- 기존 Native probe의 2초 표본에 Gazebo Ruby 주 TID의 runtime, runnable, timeslices와 표본 bracket을 추가합니다. 스레드 및 프로세스 시작 tick을 확인합니다. 양쪽 동일한 프로브와 제품 설정을 사용합니다.
- 기존 CI 47283176405는 출발점의 컴포넌트 증거입니다. 신규 계측과 순서 분기는 지역 범위 단위 검수 30개 및 구문 검수로 확인했습니다. 이번 실행의 RTF, STOP 및 종료는 별도 증거로 판정합니다.

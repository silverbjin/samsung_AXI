# MVP ECM 통합 주행 역전 원본 조사

- **PASS · 원본 비교.** 제품 기준 `6ba7d0c6999e92e08a6c9a15b57afa97d36a3662`, 실행 PIN `846eb0055fb16d8eaebd6cbc913592fc24774e1e`. A_ON job_9fc7b9503345와 B_OFF job_6644cd4c3f03의 Archive와 분석 입력 SHA256을 재검증했습니다.
- **관측.** TO_RETURN OFF는 경로 10개 구간 모두에서 느린 스텝을 보였습니다. 스텝 단가 +20.645초와 짧아진 시뮬레이션 시간 −8.901초가 실제 +11.744초로 나타났습니다. TO_TABLE은 40% 지점 이후 OFF의 느린 스텝이 이어졌습니다. TO_HOME·ALL_ACTIVE HOLD와 `E_LAUNCH_CHILD_EXIT_UNPROVEN` RED를 보존합니다.
- **OPEN · 첫 확인 경계.** 동일 경로에서도 격차가 지속되므로 주 스레드 CPU 실행과 runnable 대기를 우선 분리합니다. 단일 순차 비교에서는 호스트 변동과 원인 귀속이 남습니다. CI와 정지 GPU 비교에서는 주행 경계의 대기 시간을 얻을 수 없어 기존 증거를 재사용했습니다.
- **NOT_RUN · 현장 재검.** 기존 계측을 사용한 역순 B_OFF→A_ON 한 쌍을 제안했습니다. 신규 주행·CI·제품 변경은 수행하지 않았습니다. [CI ON 47261093066](https://github.com/silverbjin/samsung_AXI/actions/runs/47261093066) · [CI OFF 47263276014](https://github.com/silverbjin/samsung_AXI/actions/runs/47263276014)
- **재현.** 원본 SHA256, 분석 명령과 최소 검수 조건을 보존했습니다. [교육용 보고서](../smartdish/e/performance/MVP_ECM_INTEGRATED_ROUTE_REVERSAL_REVIEW_KO.md)

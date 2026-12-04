# QW P2: 스케줄러 지표 읽기 전용 계측 부품

- 기준 3814cb138286247cbc9a6d68c5b608e7cfa8bc4f, [Draft PR #94](https://github.com/silverbjin/samsung_AXI/pull/94). P1의 적재 반복 편차 8.10%p를 solver 원인으로 단정하지 않는다.
- 기존 프로세스 트리 샘플러를 재사용해 PID/TID 시작 시각을 검증하고 schedstat의 CPU 실행 시간과 runnable 대기 시간을 읽는다. 관측이 비활성/미제공인 경우 zero로 해석하지 않는다. 관측 자체의 wall-time을 기록해 다음 대조에서 overhead를 볼 수 있다.
- 테스트: `PYTHONPATH=scripts python -m unittest discover -s tests -p test_smartdish_qw_to_return_p2_schedstat.py -v` 3/3 PASS. Linux procfs 자기 프로세스 스모크 PASS. P2 실제 WSL2 GUI와 observer contrast는 NOT_RUN.
- 다음: 정지 GUI fixture에 단일 관측 변수 대조 및 샘플링 유무 대조를 연결한다. 원본이 필요하며 제품 센서·물리·안전·정상 종료 계약 및 최종 인수 HOLD를 유지한다.

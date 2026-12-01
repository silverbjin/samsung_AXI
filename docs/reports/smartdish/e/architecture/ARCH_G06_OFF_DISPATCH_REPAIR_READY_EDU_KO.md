# G06-01 Owner OFF 오류 수정 및 단일 진단 실행기 출고
기능 후보 6841b481e7cbe2cc1afcc1cbada4e6d04c773c82, bootstrap SHA256 110ce98d63e4a8d35f74b742a843b60e53c15cd76a6f0ae94061282cfd0b8c3e. 집중 검수 Run46546907444 Job142299940566 SUCCESS (5/5 dispatch, 36/36 contracts, 42 subtests). 기존 G05 PIN 보존. 새 wrapper PIN 7d4281e72337bedf24b89b2dd4322d3a80fe9ea4, SHA256 87ed99c8e7579db9225540f78e78f8bbea01b5bef26d7c9a74b7066e92bc36e1; Run46547103825 Job142300639015 SUCCESS (6/6, partial prompt child waits for input, exact old/new paths, failure/missing/sidecars preserved). 기존 원본 Localization probe function 유지. 실제 Owner 재검수는 미실행, G06 HOLD. 사용자 실행 명령:
```bash
PIN=7d4281e72337bedf24b89b2dd4322d3a80fe9ea4
FILE="$HOME/smartdish_e_g06_diagnostic.py"
curl -fsSLo "$FILE" "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$PIN/scripts/smartdish_e_g06_diagnostic.py" \
 && printf '%s  %s\n' '87ed99c8e7579db9225540f78e78f8bbea01b5bef26d7c9a74b7066e92bc36e1' "$FILE" | sha256sum -c - \
 && /usr/bin/python3 "$FILE" off-test
```
명시적 사용자 승인/GUI 요구, 자동 승인 없음. ZIP 하나 제출. G05 원본 PASS 범위 및 기존 Owner RED 보존; 실제 물리 미션/AI 모델/안전 기준/시간 계약 변경 없음. 유료 API 사용 없음, main HOLD.

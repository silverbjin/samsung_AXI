# SmartDish E — 원래 WSL2 개발 PC 재진단 출고 (2026-11-30)

## 작업 정책
인수/진단 실행기는 GitHub에서 버전 관리한다. 사용자 배포는 변경 가능한 branch URL이나 첨부파일이 아닌 immutable release commit + SHA256 검증 + 한 번의 붙여넣기 명령을 사용한다. 다운로드 실패/해시 불일치 시 실행하지 않는다. 원래 PC 환경 확인을 우선하며, 시간 지연 자체만으로 코드 수정·전체 CI 반복을 하지 않는다.

## 이 실행기의 범위
`scripts/smartdish_e_wsl2_reaudit.sh`의 배포 파일 SHA256은 `92089f5f5d49d1157d61a3f05c37b49ce2acdb2c8a223ef37346cc6b288109c6` (Git blob `b60c83a6a4a1bb2be571a2e3d75f3d5c5fec49df`). 이전 제공 파일과 완전히 동일한 바이트. Bash 구문 및 내장 Python compile 검사 완료. 실제 사용자 WSL2 실행은 NOT_RUN. 시스템 모드 기본 90초는 측정 구간이며 합격 기준 아님. 별도 mission 모드는 합성 모델, 실제 Gazebo GUI 및 수동 승인; Owner L3와 실제 private 모델은 범위 밖. 기존 안전 기준/시간 가드 변경 없음. ROS/PyTorch/Windows 설정 자동 수정 또는 설치 없음.

제품 실행 PIN `fde75feff41b8ca6c8a985073e8c9b977d7999af`, 실제 R4 CI 기능 PIN `e2afd5200e4addf3517e349394570dfd2964b2c3`. 진단 배포 커밋과 제품 실행 PIN 구분. `--mission`은 내장 PIN의 기존 owner runner를 다운로드하고 Git blob을 검증한다.

## 원샷 (Ubuntu 24.04 터미널)
배포 커밋은 이 보고서와 실행기가 함께 추가된 커밋의 40자리 SHA를 사용한다. 아래 RELEASE_PIN 자리에 해당 커밋을 넣은 명령을 사용자에게 제공한다.

```bash
RELEASE_PIN=<immutable-release-commit>
SCRIPT="$HOME/smartdish_e_wsl2_reaudit.sh"
curl -fsSL --retry 2 "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$RELEASE_PIN/scripts/smartdish_e_wsl2_reaudit.sh" -o "$SCRIPT" &&
printf '%s  %s\n' 92089f5f5d49d1157d61a3f05c37b49ce2acdb2c8a223ef37346cc6b288109c6 "$SCRIPT" | sha256sum --check --strict &&
bash "$SCRIPT" --system
```

먼저 `--system` 증거를 검토한 후 필요할 때만 `--mission`을 같은 고정 SHA 명령으로 제공한다. 출력된 E_WSL2_REAUDIT_ARCHIVE 및 E_WSL2_REAUDIT_SHA256 두 파일 제출. 이번 커밋은 진단 배포 파일 및 보고서만 추가, 제품 코드·기존 CI 계약·main 불변.

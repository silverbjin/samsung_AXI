# E-PROD-08 신규 WSL2 환경 bootstrap
## 원인
사용자 DESKTOP-4B51LPI에서 기존 Owner PIN 103d13be6edd99e6367eec382adc93d95a9b1a39 실행 시 E_OWNER_PIN_OR_PRIVATE_CHECKPOINT_REQUIRED. 정확한 코드 조건은 SHA 형식/절대 경로/일반 파일 존재/심볼릭 링크 금지. 제공 PIN 형식은 정상, 새 PC의 실제 파일 존재 여부는 미확인. 기존 runner는 승인 모델 및 기존 C venv를 전제로 하므로 신규 환경을 준비하는 별도 wrapper가 필요하다.
## 설계
- E owner PIN 103d13be... 그대로, C 원본 installer SHA ea0de9ce0c5b9ee1c500421b9de0feea5f68cffc, C 설치기와 runtime guard 및 Owner 실행기 exact Git blob 검증. 기존 A/B/C/D/E 물리 실행 코드 변경 없음. 새 bootstrap은 자체 source PIN 검증.
- Ubuntu 24.04 x86_64 WSL2 GUI 실제 TTY. 누락 apt 패키지만 명시 동의 후 설치, 공식 ROS apt source 1.3.0 noble asset SHA256 검증, 기존 ROS source 설정은 덮어쓰지 않음. OS/WSLg/Windows 드라이버 자체 설치는 별도 선행조건. 소프트웨어 렌더러 차단, 자동 GPU 설정 변경 없음. 기존 C venv는 read-only guard 통과 시 재사용, 없을 때만 원본 C 설치기 실행, 기존 불완전 환경 자동 삭제/덮어쓰기 금지. System pip/재학습/공개 weights fallback 없음.
- 승인된 모델 44,786,668B / SHA256 6afdcfe526e6dfd7e19e934e9af405d13d2fc4f4f940291ec0ff97cfadd6ab7c. Owner 보유 원본을 USB/Windows 경로에서 전달, 복사 후 SHA 확인 및 exclusive atomic publish, 권한600, 기존 파일 보존. 모델 bytes는 저장소/증거/네트워크 업로드 금지. 원본이 없으면 --run/--preflight 중단, --prepare는 환경 설치 뒤 model HOLD. 정상 파일 있으면 재사용. 
- --prepare: 환경만 준비, --preflight: 기존 Owner 빌드까지 NO_GOAL, --run: Owner 기존 승인 TTY/GUI 실제 시나리오. 기본 --run. bootstrap 로그 TAR/SHA는 Owner 실제 실행 증거와 분리. C installer는 기존 자체 증거도 생성. 
- ROS apt official upstream: https://github.com/ros-infrastructure/ros-apt-source/releases/tag/1.3.0, asset digest f31d84adf5054c7d60ded0e82c0f776a77ea33af53d08f40b9ad7c94cca55296 (release API). ROS apt 패키지 버전은 신규 PC에서 설치 시 기록, 고정된 이전 CI 버전과 동일하다는 주장 없음.
## 검수
L0 synthetic fixture: valid import/reuse, bad digest/size, existing wrong target preserved, symlink refusal, exact upstream pins and no retraining, bash syntax. 실제 Windows WSL2 GPU / apt 설치 / torch install / private checkpoint load는 사용자 실행 전 미검증. L2/B QA 성공 PIN 보존. main 병합 없음. 

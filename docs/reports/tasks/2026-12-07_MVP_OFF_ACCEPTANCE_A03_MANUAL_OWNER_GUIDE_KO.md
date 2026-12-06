# A03 — AI OFF 실제 사용자 인수

A01 정식 프로파일 런타임 및 A02 독립 QA의 컴포넌트·역사적 물리 replay를 완료했다. A03의 새 실제 Owner run과 strict archive QA는 아직 수행하지 않았다. 과거 run435는 진단 기록이며 인수로 승격하지 않는다.

정식 릴리스 커밋의 정확한 SHA로 Owner WSL2 Ubuntu-24.04 GUI 환경에서 다음을 수동 실행한다. (PIN은 릴리스 커밋의 전체 SHA, checkout은 해당 PIN과 일치해야 한다.)

\`\`\`bash
cd "$HOME/samsung_AXI_e_product_recovery/$PIN"
SMARTDISH_E_SOURCE_SHA="$PIN" SMARTDISH_E_OWNER_RELEASE_SHA="$PIN" \
SMARTDISH_E_MVP_OFF_ACCEPTANCE_PROFILE=MVP_OFF_ACCEPTANCE_V1 \
bash scripts/smartdish_e_product_owner_once.sh --off-test
\`\`\`

1. 실제 터미널에서 YES-E-OFF-TEST-GO를 입력한다.
2. Owner OFF UI에서 T03 선택 후 수거 시작 버튼을 직접 누른다. AI OFF, 적재 10초, 반납 5초.
3. HOME → T03 → DISH_RETURN → HOME. UI COMPLETED 이후 정상 종료 및 archive/QA 생성.
4. 새 run ID와 원본 archive+sidecar, 독립 QA 결과를 JOIN한다. 모든 필수 안전/기능/물리/원본/RTF 검수 통과 전에는 인수 HOLD.
5. Gazebo 종료 오류만 기존 정책에 따라 진단으로 보존한다. STOP·원본·다른 프로세스 종료 오류는 PASS로 처리하지 않는다.
6. 자동 클릭, 진단 모드, 과거 run 재라벨링 금지. main 병합이나 AI ON 전환은 이 릴리스에 포함되지 않는다.

기존 A01/A02 테스트 및 성능 실험은 반복하지 않는다. 사용자 수동 TTY와 UI 클릭은 SentinelX로 대체하지 않는다.

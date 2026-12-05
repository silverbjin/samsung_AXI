# MVP Pose Worker startup 복구
- Run 47254093166 startup_failure, jobs 0, Copilot 호출 0. Check annotation endpoint 미지원; P3 reusable workflow의 write jobs와 read-only caller permission 충돌 가설. 권한 확대 없이 기존 CLI command_contract만 재사용, MVP gate/model/validate jobs 독립 workflow로 분리. 기존 P3 worker byte 원복. 동일 request 1회 재검수.

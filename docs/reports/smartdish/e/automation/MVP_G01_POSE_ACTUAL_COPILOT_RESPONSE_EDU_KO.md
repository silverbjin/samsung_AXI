# MVP G01 실제 Copilot 응답 회수와 포맷 복구
- Run 47254189996 gate 및 model SUCCESS, 실제 모델 응답 PATCH, independent validate FAIL: corrupt patch at stdin:25. 원본 JSON patch 끝에 LF 없음, hunk 내용 승인한 두 삽입 일치. 2 ZIP 직접 SHA256/CRC 검증. 실제 Copilot 1회, 추가 과금 독립 telemetry 미검증, paid fallback 없음.
- 원본 응답 보존, LF만 추가하여 별도 read-only job에서 git apply --check, 정확한 후보 bytes와 safety 원본 비교. 모델 재호출 없음. 제품 소스 미변경, native 결과 전 안전/Owner/RTF HOLD.

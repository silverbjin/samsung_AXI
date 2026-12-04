# G04 ECM 단일 요인 CI 진단
- 기준 actual OFF 47261093066 (DDS clock ALL_ACTIVE61.1506%, TO_RETURN52.3388%), full ECM/STOP 내부 검수 PASS, Owner HOLD. 준비 커밋 0a442db29a13cf3494ab1fe9bcf61c1d24806454의 ECM 변경만 적용. Contact detail 후보는 PARK.
- CI isolated OFF + MVP_LIGHT + domain198/LOCALHOST + explicit request only. 기존 물리/센서/실시간 Witness/TF/STOP/Nav2/transfer 유지. DEV manifest not acceptance; reduced ECM review pass:false/NOT_RUN, independent strict B not executed, distinct screen verdict. 기존 QA_FULL default unchanged. No Local admission. 기존 Terminal Relay 재사용, no orchestrator source change.
- 성능 비교는 동일 조건의 실제 경로, DDS clock diagnostic only; Native WSL2 RTF80 검수 아님. 성공 전 개선량 주장 금지. 첫 fail history audit, no threshold relaxation.

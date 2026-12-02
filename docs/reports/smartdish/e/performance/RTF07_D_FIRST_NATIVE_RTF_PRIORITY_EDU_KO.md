# RTF07 D 우선 실제 제품 Native RTF 검수 (2026-12-02)
## 결정
기존 A→B→C→D 순차 스크리닝 대신 D(RTF04 native recorder + RTF05 offline TF evidence + RTF06 isolated TF ingress)를 먼저 실행한다. 사용자 요청에 따라 추가 최적화는 D의 실측 및 strict QA 이후 판단한다. 동일 PIN/GUI/입력에서 유효한 A 대비 개선 효과는 별도 판정한다. A RED를 PASS 기준선으로 취급하지 않는다.
- Product PIN ee53130aa8cc469e8650a20ca51b4d6e92b05fe0. CI 46796247357 protocol/actual-off/independent-qa/terminal 모두 success 재확인.
- Owner DESKTOP-EDHHFAG: 이 PIN의 runs 디렉터리 없음 확인. D 실측 미수행. 수동 TTY 승인 및 T03 시작 필수. 자동 승인 금지.
- D flags: SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER=1, SMARTDISH_E_RTF05_OFFLINE_TF=1, SMARTDISH_E_RTF06_TF_INGRESS=1, SMARTDISH_E_RTF07_PASSIVE_RVIZ=1, SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT=0. NVIDIA WSLg GUI, AI OFF.
## 원본 A 읽기 전용 재분석
source f3185b76aeff48799aa8ce24219bb2774b199073, run 20261202T015656Z-17385.
nav accepted→terminal 3/3 SUCCEEDED, stop_verified 3/3, supervisor process_exit=1, cleanup clean, runner exit=1. strict QA 없음. 진단만.
| leg | native RTF | stats n | contact pair median/max | DDS received rows/s | CDR MiB/s | GPU median/max % |
|---|---:|---:|---|---:|---:|---|
| TO_TABLE | .422863985 | 993 | 4/4 | 919.80 | .741 | 38/42 |
| TO_RETURN | .250478444 | 2592 | 5/5 | 812.15 | .852 | 38/46 |
| TO_HOME | .405136070 | 1546 | 4/4 | 881.74 | .710 | 37/43 |
| ALL_ACTIVE | .333187618 | 5562 | - | - | - | - |
ALL_ACTIVE native real/steady=.9999995002; pause=0; max gap=242.29ms; edge gaps 86.84/57.14ms. No evidence of clock ratio explaining low RTF. CDR bytes calculated from base64 length minus padding; ECM by native sim interval, DDS by receive steady interval. TO_RETURN c000 115369112 bytes, c025 114401192 bytes; both 66358 rows. GPU device-wide not per process. Top Python main threads median CPU 96.9/92.7/83.8% of one logical CPU in return, ruby 72.4%, RViz 54.9%; thread names not sufficient for role attribution.
## 병목 우선순위
1. Loaded physics/contact + observer/bridge/recorder shared load: strongest segment association, not causal proof. D removes part of observation overhead; compare RTF per leg and contact payload rates normalized per sim second; preserve all mandatory contact/physics evidence. If return still slow, isolated original-world same static loaded/unloaded controlled tests, physics update timing and observer callback CPU measured separately.
2. Python raw recorder/safety writer/TF scheduling: isolated RTF04 CPU/row reduction 62.36%, RTF05 live writer 18.16%, RTF06 TF median latency reduction 98.63%; not additive and not product RTF. D actual receipts and per-thread attribution first.
3. Gazebo GUI/RViz/bridge scheduling: A GPU median 37–38%, maxima 42–46%, no device-wide saturation evidence; single-thread CPU and rendering waits still possible. Same passive RViz all matched arms. No GUI omission for acceptance.
4. Clock/environment: A native real/steady almost 1, no pause; lower priority unless D evidence invalid. No Windows setting changes.
## Decision
D all four native RTF >=.8 plus original strict B/raw/safety/RTF04/05/06 + clean shutdown -> RTF08 confirmation, no speculative optimization. D valid but below .8 -> target lowest leg; matched A if strict baseline missing, then one factor per experiment. Any product/QA RED -> first evidence-based repair, no repeated identical run or safety relaxation. D first may establish target but cannot quantify causal improvement against old A RED; valid same PIN A/D needed for that. AI ON HOLD. No paid AI.

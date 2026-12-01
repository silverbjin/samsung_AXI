# ARCH-G02-04 DBG01 — 최초 실제 관측 RED
- Source: e6ef3e746b09c38207e12fb59ffce4588958e18e
- Run 46367038402 / actual job 141675013537 / independent job 141680362695: both FAIL.
- Artifact 15353462071 ZIP SHA256 39b669f60e4677b73a43216eb86d757dfdc44bcdf0720a39bcb5e69ddb3ce6a9; TAR SHA256 ca153fba744e442401a197b13f817832fc76f16aaf21e0d70e180bd1db7f453b. 112 internal hashes verified offline.
## WHAT / WHY / AS-IS
Actual product shadow attached; C real synthetic model loaded and thresholds set/get. UI request publish call recorded, no request at A/D/shadow, 0 accepted Nav2 goals. First fault E_PRODUCT_SESSION_TIMEOUT; D SAFE_HOLD, nav quiescent, clean child exits. No motion qualification.
## PROBLEM / EVIDENCE / ROOT CAUSE
UI request id 7fc4a717d66442d38506dcbbe3a51812 at steady 227.740857296; A DDS 3253 status only; D 3252 IDLE plus 1 SAFE_HOLD. Recorder 812240 rows, 0 local drops; no request; 5583 TF samples, 5252 current exact; no loaded dish observation. Request delivery absent; missing intended DDS discovery at click is a hypothesis, not established root cause. UI context invalid is subsequent cleanup.
Independent QA both failed intake E_TAR_LIMIT, raw DDS file 1095337066 bytes and whole TAR expanded 1380049787 bytes; limits 400MB/member and 1GB total unchanged. Original logical raw SHA d501d57f2341a1be2f1faa93ab3c6aee7d620ddd67a5e47b24bd06667cf95a63. Offline gzip level 1: 91488021 bytes; decompression same SHA. No original altered.
## TO-BE / HOW
CI-only UI gate requires unique intended mission manager endpoint plus all matched compatible subscriptions; record at click and publish. Passive observer alone insufficient; no retry/duplicate or deadline change. Separate recorder writes gzip losslessly, logical hash unchanged, QA streams decompression. Contact topics event-only; configured coverage and positive existing witness coverage checked; B physical QA unchanged. Full live rerun triggered only by explicit evidence-backed marker after focused tests.
## TEST / RESULT
New L0 gzip and contact manifest tests; actual DDS late D vs observer-only fixture and compressed TF recorder regression. Pending CI at commit. Prior L0 146 and TF DDS L1 were PASS at original source, not qualification.
## LIMITATION / LESSON
Transport discovery not delivery receipt. Gzip adds writer CPU and must verify real loss count. No safety guard change, no safety equivalence, no G03 start, no release. Do not extend timeout to fix absent request. Reuse original failure evidence and only rerun full mission after focused GREEN.

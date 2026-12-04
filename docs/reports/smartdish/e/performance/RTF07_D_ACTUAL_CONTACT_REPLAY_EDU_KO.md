# RTF07 actual D native Contact replay
Source 7e158a1c115da46caaf59174f2ad6b962f623517; run 20261202T033127Z-22946; job job_edc2cc33a417.
Verified native spool SHA256 96a2e0a9a7c79133560b5272d728286349b798b98e63f24aa328f0923c8ec6dc, all 487922 records validated, selected 261439 Contact CDR, native library SHA256 9fd0c3d9461ef5168394e4730f8f24b597d15973a61af45f66e9eaa5674e648e. Alternating typed/native decode order, all fields equal, 262 state checkpoints and 9 negative cases passed. No product or motion acceptance.
| segment | Contact rows | typed CPU s | native CPU s | reduction |
|---|---:|---:|---:|---:|
| IDLE | 31323 | 7.660086 | 0.494113 | 93.55% |
| TO_TABLE | 43031 | 10.091854 | 0.688826 | 93.17% |
| TO_RETURN | 129680 | 34.422662 | 2.000618 | 94.19% |
| TO_HOME | 57405 | 13.732477 | 0.943759 | 93.13% |
| ALL | 261439 | 65.907078 | 4.127316 | 93.74% |
Replay counts reflect independent recorder receipts, not actual Safety Shadow received callback counts (191014). No causal whole-product RTF improvement can be inferred. Native projection admission must preserve all typed fields used by existing safety logic; separate graph/TF/Contact factors; don't silently enable retry_original_pairs or change exact-stamp registration semantics. Previous isolated live DDS CPU improvement 21.28% remains distinct from offline decode result. Next D+ qualification only after shutdown reproduction and contract audit. No paid API.

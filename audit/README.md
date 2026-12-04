# Candidate extraction checks

The same response may contain several descriptions and explanatory text. The script tests selection by recorded span, first paragraph and full response. It preserves an unresolved target as missing and demonstrates how substituting zero changes the median in a separate synthetic check.

The 16 constructed cases include paired changes to the target or its surrounding text. The checks reproduce the expected selections, word counts and literal fact matches. Literal matches only test extraction behavior. The two small aggregate files document cohort counts and medians. Neither contains individual client responses.

## Why the evaluated span matters

A response can contain a usable description followed by an explanation. Counting both makes the description look longer. On **the same 436 responses**, median length was 51 words for the complete answer, 32.5 for the first description and 33 when preferring the recommended candidate. The [matched summary](analysis/candidate_length_summary.csv) holds the sample constant.

The wider archive had 649 descriptions across 50 images and 13 model labels. The review covered 640 descriptions. Its 225 issue records concerned 142 descriptions. [Review dispositions](analysis/review_counts.json) include disputed leads and rejected suggestions. Treating all 225 as verified errors would inflate the count.

Run `python audit/check_targets.py` from the repository root. It checks the archived arithmetic and replays constructed pairs. Try changing the selected span in a disposable copy of a fixture. The expected-text check should fail, making the dependency on the extraction rule visible.

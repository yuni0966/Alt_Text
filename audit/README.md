# Alt text data audit

Which part of an answer did we evaluate? Could a reader use it for the intended task? Would a similarity score catch a correct number attached to the wrong object?

I investigated these questions in a university team project using an authorized AWS research environment. This portfolio contains aggregate findings and portable versions of selected diagnostic code. [Read the evidence and methods](FINDINGS.md) for all eight investigations and their limits.

![Median and interquartile word counts across the same 436 responses](lengths.svg)

## Run the checks

From the repository root, use Python 3.10 or later. No packages, credentials or network access are required.

```sh
python audit/check_targets.py
python audit/task_sufficiency.py
python audit/reproduce.py
python audit/plot.py
```

| Entry point | What it checks | Expected result |
|---|---|---|
| [check_targets.py](check_targets.py) | Candidate boundaries, missing values and literal matches on authored examples | 16 conditions in 8 pairs |
| [task_sufficiency.py](task_sufficiency.py) | Enumerate compatible interpretations and compare answers for every condition | 18 of 24 conditions determine one answer |
| [reproduce.py](reproduce.py) | Check cohort and score totals, replay six relation triples, 18 evidence cards and six uncertainty examples | Bigram ranking favors the wrong swap in 3/6. Coverage agrees in 12/18. Hedge detection agrees in 2/6. |
| [plot.py](plot.py) | Regenerate the chart from released quartiles | Writes `audit/lengths.svg` |

For a five-minute walkthrough, inspect G01 in the [task inputs](analysis/task_cases.json) and [possible answers](analysis/task_expected.json). Then compare P02 and E01 in the [synthetic examples](analysis/synthetic_probes.json) with their [exact scores](analysis/expected_probes.json). These are deterministic counterexamples. They provide no estimate of real-world model error rates.

## What can be verified?

* **Public.** Replay individual constructed cases and verify consistency of published counts. [Cohort](analysis/cohort.json), [review dispositions](analysis/review_counts.json) and [score history](analysis/score_history.json) have different denominators.
* **Authorized local use.** `python audit/reproduce.py --records PATH_TO_LOCAL_EXPORT` regenerates the cohort summary from the derived statistical export and checks every released field. It reads locally. Keep the export outside this repository.
* **Restricted.** Original images, responses, feedback, case annotations, internal reports and identity mappings are excluded. [Fingerprints](analysis/source_fingerprints.json) support matching with an authorized archive. A hash alone cannot reproduce a private analysis.

The historical work was collaborative. This edition adapts the original diagnostics for offline use and adds documentation, paired statistics and consistency checks with AI assistance.

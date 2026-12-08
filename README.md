# Alt Text: data quality, factual verification and generation

**Yuanzhe Ni** · Data quality, model adaptation and factual verification

An image description can contain the right number and still attach it to the wrong row. That failure motivated my work on two related questions. Which part of a generated response should we evaluate? When several readings of a table are plausible, what evidence justifies an automatic decision?

I led a six-person capstone team at the University of Sydney, designed verification experiments and contributed to the image Q&A prototype. The Qwen experiments explore a separate question about correcting generated text.

## Start with a project

| Project | What to inspect | Run locally |
|---|---|---|
| [Data quality audit](audit/) | Response cleaning, task sufficiency and factual errors that overlap scores miss | `python audit/check_targets.py` |
| [R7 factual verifier](r7/) | Competing table interpretations, abstention and selective rereading | `python r7/check_results.py` |
| [Qwen2.5-7B adaptation](qwen/) | Joint edits, residual correction and planning in PyTorch | `python qwen/check_operators.py` |
| [Image Q&A prototype](prototype/) | Go context assembly, conversation boundaries and Vue accessibility | `cd prototype && go test ./...` |

## What did the data audit find?

Across 436 matched responses the median length fell from 51 to 32.5 words when measuring the first description. Yet 248 responses had unchanged lengths. The [audit report](audit/FINDINGS.md) explains the paired comparison, traces 1,655 historical score rows to 975 evaluation units and includes runnable tests of task sufficiency, relation swaps and evidence conflicts.

## What changed on the archived table benchmark?

![Paired comparison. Correct coverage rose from 79.06% to 83.70%. In a separate workload, second reads fell from 276 to 190.](figures/paired.png)

Across 1,920 decidable claims, 101 became correct and 12 previously correct decisions moved to review. The net gain was **89 correct decisions**. Unsafe approvals fell from 5 to 0 among 2,878 at-risk claims. The risk and decidability denominators overlap.

The [full comparison](r7/) separates the earlier role-recovery improvement from R7's reduction in second reads. These are controlled table claims from 128 synthetic source tables. All three seeds saw the same 3,840 claims. The comparison does not establish zero risk or general image accessibility.

## Try it without a GPU

Use Python 3.10+ for the audit and archived arithmetic. Both checks use the standard library. To exercise the actual first-read guard, install NumPy and Pillow 9.1+ and run `python r7/check_guard.py`. The Qwen operator checks use PyTorch 2.x on CPU. The Go tests require Go 1.25+ and no external services.

Each project explains what the checks reproduce. The repository contains selected source, synthetic fixtures and aggregate counts. Model weights, customer records and private training traces stay outside the repository. The Go application and research verifier have separate execution paths.

## Attribution

The data audit, verifier and application grew out of collaborative project work. The prototype excerpt retains its [original MIT notice](prototype/LICENSE). Documentation, packaging, illustrations and additional checks were prepared with AI assistance. [File checksums](SHA256SUMS) cover this snapshot.

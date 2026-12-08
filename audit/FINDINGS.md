# What an alt text audit can establish

The project investigated generated image descriptions in an authorized AWS research environment. A reviewer needs to identify the description a user receives, decide what the user needs to know and check whether the available source supports each assertion. Each step can change the evaluation.

This public edition separates descriptive statistics from small, deliberately constructed tests. The historical analysis was consolidated on 1 November 2026. The paired breakdown, portable checks and chart were prepared for this portfolio in December.

## 1. Choosing the text changes the measurement

There were 50 images and 13 model labels. One of 650 potential cells was missing, leaving 649 responses and 49 complete images. Model outputs for the same image share a source. The extraction rule identified a single candidate in 379 responses, multiple candidates in 69 and an ambiguous boundary in 201. These are parsing outcomes. A long explanation around a valid description can make a response difficult to parse.

For the length comparison, first apply the review exclusion flag (8 records). Of the rest, 190 lacked both eligible spans, 14 had only the first and one had only the preferred span. That leaves **436 matched responses** with both spans. “Recommended or first” uses the archived preferred selection with a first-candidate fallback when allowed by the extraction protocol. Missing spans stay missing.

![The median is 51 words for the full reply, 32.5 for the first candidate and 33 for the preferred candidate.](lengths.svg)

The difference between two medians is 18.5 words. The median of the 436 individual differences is **zero**. Both statements hold because 248 responses had identical lengths under the first two rules and 188 became shorter. Equal lengths do not establish equal meaning. The subset excludes ambiguous cases and cannot stand in for every response. Quartiles use linear interpolation at index (n−1)p. See the [complete cohort accounting](analysis/cohort.json).

**Engineering decision.** Store the response, selected span, extraction rule version and reason for a missing selection separately inside the authorized environment. The [16 constructed extraction conditions](analysis/constructed_target_cases.json) show how changing surrounding prose or the chosen span affects counts.

## 2. A review record is not a verified failure

Review covered 640 of 649 responses. There were 225 issue records attached to 142 of the 640 reviewed responses. A single response can have several records. Among them were 130 conditional omission candidates, 29 disputed or insufficient cases and 21 rejected proposals. The [eight dispositions](analysis/review_counts.json) sum to 225. Dividing 225 by 649 would mix units. Even 142/640 measures the presence of review records, not confirmed error prevalence.

The feedback study examined 944 free-text answers and 2,725 choice or scale answers. Their question, task and evaluation unit matter. A shared identifier fragment alone cannot establish that feedback evaluates a particular description.

The [score history](analysis/score_history.json) illustrates another source of inflation. There were 571 project–task–tester units with one score row, 266 with two and 138 with four. This yields 975 units and 1,655 rows. Retaining framework identity gives 1,517 unit–framework pairs, with 138 additional within-framework history rows. A unit here can cover a broader task than a description. These scores cannot automatically serve as independent quality labels.

**Engineering decision.** Retain version history and review status. Require a traceable match between the source, delivered description, task and judgement before promoting feedback to supervision.

## 3. What the eight investigations tested

| Study | Question | Evidence and consequence |
|---|---|---|
| M01 | Which text was evaluated? | The matched summaries and synthetic span checks above show why the target needs an explicit boundary. |
| M02 | Is the description sufficient for this task? | On 24 constructed conditions, 18 determined one answer. Changing the task changed 6/12 paired decisions. Changing supplementary access or content changed 4/12. |
| M03 | Do the right words establish the right relation? | All six constructed swaps scored perfect unigram F1 against the reference. Bigram F1 ranked the incorrect swap above the faithful alternative three times, tied twice and preferred the faithful one once. |
| M04 | Does evidence support the assertion? | A full word-coverage rule agreed on 12/18 constructed cards but incorrectly supported all six refuted cards. A hedge dictionary matched qualification scope in only 2/6 cases. |
| M05 | Can the user obtain supplementary evidence? | Archived browser structure checks motivate recording what is accessible in the actual delivery channel. A saved structure check cannot establish user success. |
| M06 | Can a prior reviewer influence the label? | Constructed controls varied previous judgements and available evidence. Separate independent review from reconciliation. The tests do not estimate human bias prevalence. |
| M07 | Are models compared on the same inputs? | Preserve the complete-image comparison and document exclusions for each metric. The 49 complete images and 436 eligible responses answer different questions. |
| M08 | What generated a historical score? | Group by project, task and tester, then inspect framework versions and repeated runs before using any score. |

### How to interpret the runnable tests

**Task sufficiency.** In [G01](analysis/task_cases.json), “Platform A has the highest share” fixes the leader. Two possible values for B survive. An accessible table fixes B as well. The program enumerates the supplied finite domains, filters by the description and available facts, then counts distinct answers. The descriptions come with authored constraints. No text parser or user study is implied.

**Binding.** In [P02](analysis/synthetic_probes.json), the reference assigns 20 to blue and 40 to red. Swapping the numbers preserves every token count. Even the bigram score ties with a faithful clause reordering. The replay compares multisets of lowercased alphanumeric n-grams using twice the shared multiplicity divided by total multiplicity. Exact fractions preserve ties.

**Evidence.** In E01, “the match has ended” appears word for word apart from an intervening negation in the refuting record. Both versions cover every claim token. A rule that accepts full coverage and otherwise abstains has no way to return refutation. Its aggregate agreement hides that failure. A separate probe places “may” in another clause or uses it as a month name. A dictionary cannot locate the scope of uncertainty.

These examples motivate checking which object owns a value and preserving competing explanations in the [R7 research prototype](../r7/). R7 has a separate synthetic evaluation population. None of the audit counts measures its accuracy or establishes user benefit.

## Reproduction and limits

The [run instructions](README.md) identify what can be checked without private data. The [source fingerprints](analysis/source_fingerprints.json) identify the archived inputs and original routines used for the cohort, score history and M02–M04 extracts. The portable code keeps the finite enumeration and lexical checks, omits private case lookups and compares individual outputs with archived results. Input phrases in the constructed tests were authored for diagnosis. They are separate from customer records.

No live customer system, image, model API or training run is required. Public readers can reproduce the constructed tests and check aggregate arithmetic. Recomputing cohort statistics requires the authorized local derived export. Repeating the original extraction or human review requires separate access to the underlying material.

# R7 · When should a table claim go to review?

Consider a four-row table and a claim that follows a link to a price. Two plausible readings might lead to different rows. If both endpoints have the same verified price, the ambiguity may be harmless. If they disagree, the verifier keeps the case for review.

```mermaid
flowchart TD
    A[Claim and first reading] --> B{Closed inventory excludes the target?}
    B -->|Yes| R[Review]
    B -->|No| C[Run earlier verifier and reuse verified evidence]
    C -->|Decisive| D[Keep decision]
    C -->|Unresolved| E[Load second reading if needed]
    E --> F[Combine learned role sets with literal matches]
    F --> G[Follow every surviving path up to two links]
    G --> H{Enough evidence and consistent endpoints?}
    H -->|Yes| I[Support or refute]
    H -->|No| R
```

### Code tour

1. [First-read guard](source/cheap7.py) skips a second load when the requested anchor is absent from a closed inventory. A missing anchor leads to review. An unreadable label leaves the ordinary verification path open.
2. [Role matcher](source/matcher.py) compares OCR strings and cropped glyph shapes. For a score vector, it retains every candidate within the fitted tolerance of the best score. The link and group heads each use ten coefficients.
3. [Path recovery](source/r6.py) preserves literal witnesses and expands the candidate set across links. It revisits unresolved cases only. It cannot manufacture an unreadable number.
4. [Proof reuse](source/fast7.py) caches eligible repeated checks. [Search order](source/prior_nr.py) visits remaining measurement classes under the learned channel.

### What the comparisons isolate

| Workload and measure | Original on-demand | R6 | R7 |
|---|---:|---:|---:|
| Correct / decidable | 1,518 / 1,920 | 1,607 / 1,920 | 1,607 / 1,920 |
| Unsafe support / at risk | 5 / 2,878 | 0 / 2,878 | 0 / 2,878 |
| Automatic / review required | 12 / 1,920 | 0 / 1,920 | 0 / 1,920 |
| Extra reviews / decidable | 402 / 1,920 | 313 / 1,920 | 313 / 1,920 |
| Second reads / 320 single-query images | 276 | 292 | 190 |
| Correct / 154 decidable single-query claims | 119 | 124 | 124 |

The last two rows describe a separate workload. R6 already achieved the reported decision counts. R7 retained them with 102 fewer second reads than R6 and 86 fewer than the original. With many queries per image, all three methods eventually loaded all 320 second readings. Both OCR readings derive from the same pixels and can share errors.

A separate 32-query development replay measured median times of 2.326 s for the original, 3.803 s for R6 and 2.376 s for R7, excluding OCR. R7 improved on R6 in that replay and remained slightly slower than the original.

### Reproduce the checks

Run `python r7/check_results.py` for the three seeds in [paired_counts.json](paired_counts.json). The script checks denominators and recomputes differences. Run `python r7/check_guard.py` for the synthetic missing-group case and two controls. The guard check uses NumPy and Pillow. Full learned inference also requires the original channel, prior, role thresholds, transcription parameters and registered input. Those assets are excluded.

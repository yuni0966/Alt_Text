# Source-grounded generation

Start with check_operators.py. It creates synthetic tensors and uses randomly initialized modules on CPU. The hidden width in the residual test is reduced to keep the check small. It exercises the actual operator definitions without downloading Qwen.

* RICCSelector combines scores for individual edits, pairwise relations and the whole proposal. The test verifies the output shape and finite energy.
* RRCE applies a gated residual update. The test checks that a fresh zero-output projection leaves the input unchanged.
* SAGRPlanner scores how source items are grouped and ordered. The test also checks that the plan validator rejects empty blocks.

The initialization module shows the adapter setup and the version checks used for resuming within a run. The configuration is a selected record of the original run. Loading a real backbone separately would require compatible Transformers and PEFT versions, model files and the full training pipeline. No trained model output is produced by the example.

## Training design and comparison

Each candidate starts from the unmerged Qwen2.5-7B-Instruct base. The recorded BF16 setup uses frozen base parameters, separate rank-16 LoRA adapters on Q/K/V/O projections, alpha 32 and dropout 0.05. Unknown supervision is masked. Semantic ties are retained where a strict ordering is unsupported.

```mermaid
flowchart TD
    A[Source evidence and draft] --> B[Shared base architecture with separate adaptations]
    B --> C[Score a joint set of edits]
    B --> D[Apply gated residual corrections]
    B --> E[Plan content groups and ordering]
    C --> F[Compare outputs on matched inputs]
    D --> F
    E --> F
    G[Baseline] --> F
```

| Comparison | Scope | Interpretation |
|---|---:|---|
| Three candidates and a baseline | 24 inputs × 4 = 96 outputs | Matched comparison material |
| Mechanism diagnostics | 6 per candidate = 18 outputs | Inspect behavior when the mechanism changes |

These counts describe the experiment size. They do not establish superiority. See [operator definitions](modules/operators.py), [semantic readers](modules/semantic.py) and [adapter initialization](modules/initialization.py).

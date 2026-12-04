"""Explicit fresh-start / within-version restore checks, separate from algorithms."""
from pathlib import Path
import json

IDENTITY_FIELDS=('candidate','design_sha256','base_fingerprint','architecture_sha256','precision','run_id')

def validate_precision(policy):
    if policy.get('precision')!='bf16' or policy.get('peft')!='lora' or policy.get('quantization') is not None:
        raise ValueError('This recorded policy is BF16 + LoRA; a quantified, explicit configuration decision is required before QLoRA')
    if policy.get('automatic_quantization_fallback'):
        raise ValueError('Automatic precision/quantization fallback is forbidden')

def validate_execution_scope(scope,candidate,stage_names):
    if not scope.get('requirements_sha256') or not scope.get('final_stop_state'):
        raise ValueError('Unified experiment requirements and stopping boundary have not been supplied')
    limits=(scope.get('stage_update_limits') or {}).get(candidate)
    if not isinstance(limits,dict) or set(limits)!=set(stage_names):
        raise ValueError('Every stage needs an explicit finite update budget, including zero for collection-only stages')
    if any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('Invalid update limit')
    if not isinstance(scope.get('generation_limits'),dict) or not scope['generation_limits']:
        raise ValueError('Missing generation scope')
    if any(type(v) is not int or v<0 for v in scope['generation_limits'].values()):raise ValueError('Invalid generation limit')

def validate_resume(checkpoint,run_root,expected):
    root=Path(run_root).resolve();path=Path(checkpoint).resolve()
    if path==root or not path.is_relative_to(root):raise ValueError('Only a checkpoint inside this v0.2 run may be resumed')
    metadata=json.loads((path/'initialization_identity.json').read_text(encoding='utf8'))
    for key in IDENTITY_FIELDS:
        if not expected.get(key) or metadata.get(key)!=expected[key]:raise ValueError('Resume identity mismatch: '+key)
    if metadata.get('origin')!='fresh_from_unmerged_base':raise ValueError('Legacy warm-start lineage is not permitted')
    return metadata

def new_optimizer(parameters,optimizer_class,**kwargs):
    """Fresh optimizer for a newly initialized version; restore is separate."""
    optimizer=optimizer_class(parameters,**kwargs)
    if optimizer.state:raise ValueError('A new optimizer unexpectedly contains inherited state')
    return optimizer

def create_new_lora(base,policy,candidate):
    """Accept an unadapted model already verified against the base manifest."""
    validate_precision(policy)
    if candidate not in policy['adapter_names']:raise ValueError('Unknown candidate')
    if hasattr(base,'peft_config') or getattr(base,'is_loaded_in_4bit',False) or getattr(base,'is_loaded_in_8bit',False):
        raise ValueError('Fresh adapters require the original unadapted, non-quantized base')
    import torch
    if base.dtype!=torch.bfloat16:raise ValueError('Actual base dtype differs from the recorded BF16 policy')
    from peft import LoraConfig,TaskType,get_peft_model
    c=policy['lora'];names=policy['adapter_names'][candidate]
    def config():return LoraConfig(task_type=TaskType.CAUSAL_LM,r=c['r'],lora_alpha=c['alpha'],lora_dropout=c['dropout'],target_modules=c['targets'],bias='none')
    model=get_peft_model(base,config(),adapter_name=names[0])
    for name in names[1:]:model.add_adapter(name,config())
    # Stage entry must explicitly re-enable its own allowlist after activation.
    for p in model.parameters():p.requires_grad_(False)
    if set(model.peft_config)!=set(names):raise RuntimeError('Unexpected adapter lineage')
    return model

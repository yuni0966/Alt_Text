"""Reuse exact single-class, full-domain B-L verifications within one immutable law and seed."""
import json
from setup_run import parse
import r2,r5,r6
import table_adapter

_original=table_adapter.outcome
_repair=r5.repair
def verified(c,law,core,seed):
    if c["sensor"]!="SINGLE" or not c["registered"] or c["interference"] or len(c["roi"])!=1:
        return _original(c,law,core,seed)
    # All public semantics are keyed. With one legal class, tie order cannot depend on event.
    key=(seed,core.RAW,json.dumps({k:v for k,v in c.items() if k!="event"},sort_keys=True,separators=(",",":")))
    if not hasattr(law,"single_proofs"):law.single_proofs={}
    if key not in law.single_proofs:
        assert len(core.D.measurement_groups(c))==1
        law.single_proofs[key]=_original(c,law,core,seed)
    return law.single_proofs[key]

def repair(mats):
    import r3
    frame=r3.current
    key=tuple(tuple(tuple(row) for row in m) for m in mats)
    if not hasattr(frame,"channel_repairs"):frame.channel_repairs={}
    if key not in frame.channel_repairs:frame.channel_repairs[key]=_repair(mats)
    return frame.channel_repairs[key]

def decide(*args):
    old_a,old_b,old_c=table_adapter.outcome,r2.outcome,r5.repair
    try:
        table_adapter.outcome=r2.outcome=verified
        r5.repair=repair
        return r6.decide(*args)
    finally:
        table_adapter.outcome,r2.outcome,r5.repair=old_a,old_b,old_c

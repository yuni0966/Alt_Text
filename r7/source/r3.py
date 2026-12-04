"""Use within-table visual identity to retain or eliminate competing paths."""
import re
from setup_run import parse,TAGS
from table_adapter import Reading,DECISIVE,state_from
import r1,r2
from ink import Frame

current=None
def prepare_frame(path,grid):
    global current
    current=Frame(path,grid)

def wordset(mats,i,col):
    return {m[i+1][col] for m in mats if m[i+1][col]}

def tag_domain(mats,i,twins):
    known=wordset(mats,i,1)&set(TAGS)
    j=twins[i]
    extra=wordset(mats,j,1)&set(TAGS) if j is not None else set()
    return known|extra or set(TAGS)

def ink_verdict(mats,claim,law,core,seed,event):
    kind,name,hops,attr,wanted=parse(claim)
    edges,twins=current.matches()
    cols={j for m in mats for j in r2.columns(m,attr)}
    if len(cols)!=1:return "U"
    col=next(iter(cols))
    if (kind=="group" and not any(r2.compatible(m[0][1],"group") for m in mats)) or (
            hops and not any(r2.compatible(m[0][2],"link") for m in mats)):
        return "U"
    if kind=="group":
        ds=[tag_domain(mats,i,twins) for i in range(4)]
        if not any(d=={name} for d in ds):return "U"
        nodes={i for i,d in enumerate(ds) if name in d}
    else:
        words=[wordset(mats,i,0) for i in range(4)]
        for j,k in enumerate(edges):
            if k is not None:words[k].update(wordset(mats,j,2))
        certain={i for i,s in enumerate(words) if name in s}
        if len(certain)!=1:return "U"
        nodes=certain | {i for i,s in enumerate(words) if any(r2.compatible(name,x) for x in s)}
    for _ in range(hops):
        later=set()
        for i in nodes:
            exact={j for j in range(4) if wordset(mats,i,2)&wordset(mats,j,0)}
            if edges[i] is not None:
                exact.add(edges[i])
            if not exact:return "U"
            later.update(exact)
        nodes=later
    bits=set()
    for j in nodes:
        vals={r1.numeric(m[j+1][col]) for m in mats}
        vals.discard(None)
        if not vals:return "U"
        for v in vals:bits.add(r2.verify_cell(j,v,wanted,law,core,seed,event))
    state=state_from(bits)
    return state if state in DECISIVE else "U"

def decide(first,other,claim,law,core,seed,event):
    result,mats=r1.baseline(first,other,claim,law,core,seed,event)
    if result!="U" and not r1.veto_claim(mats,claim,result):return result,"baseline"
    if len(mats)==1:mats.append(other())
    proposed=r2.recover(mats,claim,law,core,seed,event)
    if proposed!="U":return proposed,"verified_recovery"
    new=ink_verdict(mats,claim,law,core,seed,event)
    return new,"registered_ink_identity" if new!="U" else "unresolved"

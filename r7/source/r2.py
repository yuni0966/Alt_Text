"""R2: source-bound recovery proposals, checked against other readings and the R1 veto."""
from difflib import SequenceMatcher
from functools import lru_cache
from setup_run import parse,ALIASES,TAGS
from table_adapter import Reading,DECISIVE,WORLDS,action,fuse,state_from,outcome
import r1

@lru_cache(maxsize=16384)
def compatible(a,b):
    return bool(a and b) and (a==b or SequenceMatcher(None,a,b,autojunk=False).ratio()>=.8)

def columns(m,attr):
    return [j for j,t in enumerate(m[0][1:],1) if any(compatible(t,s) for s,f in ALIASES.items() if f==attr)]

def verify_cell(target,v,wanted,law,core,seed,event):
    bit=int(v==wanted)
    c=dict(n=4,graph=[1,2,3,0],constraints=[],sensor="SINGLE",roi=[target],registered=True,
           interference=False,words=WORLDS,observation=[bit,2,2,2,2,0],query=dict(kind="VALUE",cells=[target],value=1),
           event=event,input_status="VALID",candidate_complete=True,search_complete=True)
    mask,valid,_=outcome(c,law,core,seed)
    return mask if valid else 3

def propose(m,claim,whole,law,core,seed,event,checker=verify_cell):
    kind,name,hops,attr,wanted=parse(claim)
    if (kind=="group" and not compatible(m[0][1],"group")) or (hops and not compatible(m[0][2],"link")):
        return Reading("ROLE")
    col=columns(m,attr)
    if len(col)!=1:return Reading("COLUMN")
    ids=[row[0] for row in m[1:]]
    anchors=ids if kind=="unit" else [row[1] for row in m[1:]]
    starts=tuple(i for i,x in enumerate(anchors) if compatible(x,name))
    if not starts:return Reading("NO_ANCHOR")
    # An open-vocabulary query cannot create its own object name. At least one visible
    # object/link cell must supply that exact spelling somewhere in the registered views.
    if kind=="unit" and not any(name in (row[0],row[2]) for mat in whole for row in mat[1:]):
        return Reading("NO_SOURCE_NAME")
    if kind=="group" and not any(name==row[1] for mat in whole for row in mat[1:]):
        return Reading("NO_SOURCE_TAG")
    paths=[(s,) for s in starts]
    for _ in range(hops):
        next_paths=[]
        for path in paths:
            link=m[path[-1]+1][2]
            ds=[j for j,s in enumerate(ids) if compatible(s,link)]
            if not ds:return Reading("BROKEN",tuple(paths),starts)
            next_paths.extend(path+(j,) for j in ds)
        paths=next_paths
    bits=set()
    for j in sorted({p[-1] for p in paths}):
        val=r1.numeric(m[j+1][col[0]])
        if val is None:return Reading("UNREADABLE",tuple(paths),starts)
        bits.add(checker(j,val,wanted,law,core,seed,event))
    return Reading(state_from(bits),tuple(paths),starts)

def recover(mats,claim,law,core,seed,event,checker=verify_cell):
    a,b=[propose(m,claim,mats,law,core,seed,event,checker) for m in mats]
    result=fuse(a,b)
    return result if not r1.veto_claim(mats,claim,result) else "U"

def decide(first,other,claim,law,core,seed,event):
    result,mats=r1.baseline(first,other,claim,law,core,seed,event)
    if result!="U":
        return ("U","competing_group_path") if r1.veto_claim(mats,claim,result) else (result,"baseline")
    if len(mats)==1:mats.append(other())
    new=recover(mats,claim,law,core,seed,event)
    return new,"verified_recovery" if new!="U" else "unresolved"

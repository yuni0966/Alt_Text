"""R4: corroborated hop chains and a bounded, typed residual group domain."""
from functools import lru_cache
from setup_run import parse,TAGS
from table_adapter import DECISIVE,state_from
import r1,r2,r3

@lru_cache(maxsize=8192)
def distance(a,b):
    previous=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):
            row.append(min(row[-1]+1,previous[j]+1,previous[j-1]+int(x!=y)))
        previous=row
    return previous[-1]

def tag_set(mats,i,twins):
    ds=r3.tag_domain(mats,i,twins)
    if ds!=set(TAGS):return ds
    cells=[m[i+1][1] for m in mats]
    if len(cells)<2 or any(len(x)<3 for x in cells):return ds
    # Correlated copies supply a hypothesis under a bounded typo model, not independent votes.
    proposals=[{t for t in TAGS if distance(x,t)<=1} for x in cells]
    if proposals[0] and proposals[0]==proposals[1]:return proposals[0]
    return ds

def hop_targets(mats,i,edges):
    exact=[{j for j in range(4) if m[i+1][2] and m[i+1][2]==m[j+1][0]} for m in mats]
    near={j for m in mats for j in range(4) if r2.compatible(m[i+1][2],m[j+1][0])}
    ink=edges[i]
    if ink is not None and ink in near:
        return near|set.union(*exact)
    if exact[0] and all(s==exact[0] for s in exact) and (ink is None or ink in exact[0]):
        return near|exact[0]
    return set()

def cautious(mats,claim,law,core,seed,event):
    kind,name,hops,attr,wanted=parse(claim)
    edges,twins=r3.current.matches()
    cs={j for m in mats for j in r2.columns(m,attr)}
    if len(cs)!=1:return "U"
    if (kind=="group" and not any(r2.compatible(m[0][1],"group") for m in mats)) or (
            hops and not any(r2.compatible(m[0][2],"link") for m in mats)):
        return "U"
    col=next(iter(cs))
    if kind=="group":
        domains=[tag_set(mats,i,twins) for i in range(4)]
        if not any(name==m[i+1][1] and domains[i]=={name} for m in mats for i in range(4)):return "U"
        nodes={i for i,s in enumerate(domains) if name in s}
    else:
        words=[r3.wordset(mats,i,0) for i in range(4)]
        for j,k in enumerate(edges):
            if k is not None and k in hop_targets(mats,j,edges):
                words[k].update(r3.wordset(mats,j,2))
        if sum(name in ws for ws in words)!=1:return "U"
        nodes={i for i,ws in enumerate(words) if any(r2.compatible(name,s) for s in ws)}
    for _ in range(hops):
        dest=set()
        for i in nodes:
            ds=hop_targets(mats,i,edges)
            if not ds:return "U"
            dest.update(ds)
        nodes=dest
    verdict=set()
    for j in nodes:
        numbers={r1.numeric(m[j+1][col]) for m in mats}-{None}
        if not numbers:return "U"
        for v in numbers:verdict.add(r2.verify_cell(j,v,wanted,law,core,seed,event))
    result=state_from(verdict)
    return result if result in DECISIVE else "U"

def decide(first,other,claim,law,core,seed,event):
    result,mats=r1.baseline(first,other,claim,law,core,seed,event)
    if result!="U" and not r1.veto_claim(mats,claim,result):return result,"baseline"
    if len(mats)==1:mats.append(other())
    tmp=r2.recover(mats,claim,law,core,seed,event)
    if tmp!="U":return tmp,"verified_recovery"
    ans=cautious(mats,claim,law,core,seed,event)
    return ans,"cross_checked_roles" if ans!="U" else "unresolved"

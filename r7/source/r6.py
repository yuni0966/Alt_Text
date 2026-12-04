from setup_run import parse
from table_adapter import state_from,DECISIVE
import r1,r2,r3,r5
from matcher import role_features,allowed,TYPES

def calibrated(mats,claim,law,core,seed,event,mode):
    frame=r3.current
    if not hasattr(frame,"role_arrays"):
        frame.role_arrays=role_features(frame.path,frame.grid,mats)
        frame.role_domains={}
    if mode not in frame.role_domains:
        frame.role_domains[mode]=allowed(frame.role_arrays,mode)
    ds=frame.role_domains[mode]
    fixed=r5.repair(mats) or mats
    kind,name,hops,attr,wanted=parse(claim)
    cols={c for m in fixed for c in r2.columns(m,attr)}
    if len(cols)!=1:return "U"
    if (kind=="group" and not any(r2.compatible(m[0][1],"group") for m in fixed)) or (
            hops and not any(r2.compatible(m[0][2],"link") for m in fixed)):return "U"
    targets=[ds["edge"][i]|{j for j in range(4) if r3.wordset(fixed,i,2)&r3.wordset(fixed,j,0)} for i in range(4)]
    if kind=="group":
        if name not in TYPES:return "U"
        domains=[{TYPES[x] for x in d}|(r3.wordset(fixed,i,1)&set(TYPES)) for i,d in enumerate(ds["tag"])]
        if not any(d=={name} and name in r3.wordset(fixed,i,1) for i,d in enumerate(domains)):return "U"
        starts={i for i,d in enumerate(domains) if name in d}
    else:
        direct={i for i in range(4) if name in r3.wordset(fixed,i,0)}
        linked=[targets[i] for i in range(4) if name in r3.wordset(fixed,i,2)]
        if not direct and not any(len(d)==1 for d in linked):return "U"
        starts=direct.union(*linked)|{i for i in range(4) if any(r2.compatible(name,v) for v in r3.wordset(fixed,i,0))}
    for _ in range(hops):
        starts=set().union(*(targets[i] for i in starts))
    bits=set();col=next(iter(cols))
    for i in starts:
        nums={r1.numeric(m[i+1][col]) for m in fixed}-{None}
        if not nums:return "U"
        for n in nums:bits.add(r2.verify_cell(i,n,wanted,law,core,seed,event))
    result=state_from(bits)
    return result if result in DECISIVE else "U"

def evaluate(first,other,claim,law,core,seed,event,mode):
    mats=[first]
    def lookup():
        if len(mats)==1:mats.append(other())
        return mats[1]
    old,reason=r5.decide(first,lookup,claim,law,core,seed,event)
    if old!="U":return old,reason
    lookup();new=calibrated(mats,claim,law,core,seed,event,mode)
    return new,"role_set_recovery" if new!="U" else "unresolved"

def decide(*args):return evaluate(*args,"ink")

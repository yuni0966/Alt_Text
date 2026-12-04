from dataclasses import dataclass
from difflib import SequenceMatcher
import itertools
import re
from setup_run import ALIASES, parse

def outcome(*args):
    # The closed-inventory branch can execute without loading a CUDA runtime.
    from engine import outcome as compute
    return compute(*args)


WORLDS=list(map(list,itertools.product((0,1),repeat=4)))
TAGS={"north","south","east","west"}
DECISIVE=("S","C")


@dataclass
class Reading:
    state: str
    paths: tuple=()
    starts: tuple=()
    fragile: bool=False
    symbolic: str=""


def near(text,others):
    return any(v and v!=text and SequenceMatcher(None,text,v,autojunk=False).ratio()>=.8 for v in others)


def state_from(values):
    return "S" if values=={1} else "C" if values=={2} else "MIXED"


def view(matrix,claim,law,core,seed,event):
    kind,name,hops,attr,value=parse(claim)
    headers=matrix[0]
    objects=[r[0] for r in matrix[1:]]
    tags=[r[1] for r in matrix[1:]]
    # Group and Link role names must be visible whenever consumed.
    if (kind=="group" and headers[1]!="group") or (hops and headers[2]!="link"):
        return Reading("NO_ROLE_HEADER")
    cols=[j for j,h in enumerate(headers[1:],1) if ALIASES.get(h)==attr]
    anchor=objects if kind=="unit" else tags
    starts=tuple(i for i,a in enumerate(anchor) if a==name)
    if len(cols)!=1:
        return Reading("NO_ATTRIBUTE",starts=starts)
    if not starts:
        return Reading("NO_ANCHOR")
    weak=near(name,anchor) or (kind=="group" and any(t not in TAGS for t in tags))
    paths=[]
    for s in starts:
        path=[s]
        for _ in range(hops):
            link=matrix[1+path[-1]][2]
            matches=[i for i,obj in enumerate(objects) if obj==link and link]
            if len(matches)!=1:
                return Reading("BROKEN_LINK",tuple(paths+[tuple(path)]),starts)
            weak=weak or near(link,objects)
            path.append(matches[0])
        paths.append(tuple(path))
    masks=set(); reference=set(); unresolved=False
    for target in sorted({path[-1] for path in paths}):
        text=re.sub(r"\s+","",matrix[1+target][cols[0]])
        if not re.fullmatch(r"[0-9]+",text):
            return Reading("UNREADABLE_VALUE",tuple(paths),starts)
        bit=int(int(text)==value)
        reference.add(1 if bit else 2)
        # A registered single-row observation of a value predicate. Routing uses observed paths only.
        c=dict(n=4,graph=[1,2,3,0],constraints=[],sensor="SINGLE",roi=[target],registered=True,
               interference=False,words=WORLDS,observation=[bit,2,2,2,2,0],
               query=dict(kind="VALUE",cells=[target],value=1),event=event,input_status="VALID",
               candidate_complete=True,search_complete=True)
        mask,done,_=outcome(c,law,core,seed)
        if not done or mask not in (1,2):
            unresolved=True
        masks.add(mask)
    return Reading("KERNEL_UNRESOLVED" if unresolved else state_from(masks),tuple(paths),starts,weak,state_from(reference))


def request(first):
    return first.state!="MIXED" and (first.state!="C" or first.fragile)


def fuse(a,b):
    if a.state=="MIXED" or b.state=="MIXED":
        return "U"
    if a.state in DECISIVE and b.state in DECISIVE:
        return a.state if a.state==b.state and a.paths==b.paths else "U"
    if a.state not in DECISIVE and b.state not in DECISIVE:
        return "U"
    good,other=(a,b) if a.state in DECISIVE else (b,a)
    conflicting=any(not any(p[:len(prefix)]==prefix for p in good.paths) for prefix in other.paths)
    if good.fragile or (other.starts and other.starts!=good.starts) or conflicting:
        return "U"
    return good.state


def action(r):
    return r.state if r.state in DECISIVE else "U"

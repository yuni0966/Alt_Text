"""Training-only edit hypotheses with source-local corroboration. The query is never a numeric repair target."""
from functools import lru_cache
from setup_run import ROOT,parse,read
from learn_channel import key
from table_adapter import view,fuse
import r1,r2,r4

@lru_cache(maxsize=1)
def channel():
    return read(ROOT/"private/field_channel.json")

@lru_cache(maxsize=8192)
def variants(family,text):
    values={text} if text else set()
    if not text:return frozenset()
    rules=channel()["edits"]
    for a in range(len(text)+1):
        for b in range(a,min(a+2,len(text))+1):
            pattern=key(family,text[a-1] if a else "^",text[a:b],text[b] if b<len(text) else "$")
            if pattern in rules:
                values.add(text[:a]+rules[pattern]+text[b:])
    values.discard("")
    return frozenset(values)

def repair(mats):
    new=[[r[:] for r in m] for m in mats];changed=False
    slot_ids=[(i,j) for i in range(1,5) for j in (0,2)]
    pairmap=channel()["pairs"]
    for i in range(5):
        for j in range(5):
            a,b=(m[i][j] for m in mats)
            family="header" if i==0 else ("id","tag","id","num","num")[j]
            canon=None
            if family in ("header","tag"):
                canon=pairmap.get(key(family,a,b))
            elif family=="id":
                external={m[x][y] for m in mats for x,y in slot_ids if (x,y)!=(i,j)}
                aligned=variants(family,a)&variants(family,b)&external
                if len(aligned)==1:canon=next(iter(aligned))
            else:
                one,two=r1.numeric(a),r1.numeric(b)
                if (one is None)!=(two is None):
                    seen,other=(a,b) if one is not None else (b,a)
                    if seen in variants(family,other):canon=seen
            if canon and (a!=canon or b!=canon):
                changed=True
                for m in new:m[i][j]=canon
    return new if changed else None

def decide(first,other,claim,law,core,seed,event):
    arr=[first]
    def lookup():
        if len(arr)==1:arr.append(other())
        return arr[1]
    previous,reason=r4.decide(first,lookup,claim,law,core,seed,event)
    if previous!="U":return previous,reason
    lookup()
    recovered=repair(arr)
    if not recovered:return previous,reason
    a,b=[view(m,claim,law,core,seed,event) for m in recovered]
    proposed=fuse(a,b)
    if proposed=="U":proposed=r4.cautious(recovered,claim,law,core,seed,event)
    if proposed!="U" and not r1.veto_claim(recovered,claim,proposed):
        return proposed,"train_channel_recovery"
    return "U","unresolved"

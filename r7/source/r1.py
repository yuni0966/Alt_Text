"""R1 restores group anchors that the readers could not identify, as competing possibilities."""
from setup_run import parse,TAGS,ALIASES
from table_adapter import view,request,fuse,action
import re

def numeric(raw):
    s=re.sub(r"\s+","",raw)
    return int(s) if re.fullmatch("[0-9]+",s) else None

def veto_claim(mats,claim,candidate):
    kind,name,hops,attr,wanted=parse(claim)
    if kind!="group" or candidate=="U":
        return False
    # In a registered cell one clean lexical reading can explain an unreadable one.
    # Distinct legible alternatives remain possible. Two unrecognized copies leave the tag open.
    possible=[]
    for i in range(4):
        legible={m[i+1][1] for m in mats if m[i+1][1] in TAGS}
        if not legible or name in legible:
            possible.append(i)
    for m in mats:
        cols=[j for j,h in enumerate(m[0][1:],1) if ALIASES.get(h)==attr]
        if len(cols)!=1:
            continue
        for start in possible:
            nodes={start}
            for _ in range(hops):
                nxt=set()
                for i in nodes:
                    dest=[j for j in range(4) if m[j+1][0] and m[j+1][0]==m[i+1][2]]
                    nxt.update(dest or range(4))
                nodes=nxt
            for i in nodes:
                value=numeric(m[i+1][cols[0]])
                if value is None or ("S" if value==wanted else "C")!=candidate:
                    return True
    return False

def baseline(first,other,claim,law,core,seed,event):
    a=view(first,claim,law,core,seed,event)
    mats=[first]
    if request(a):
        second=other();mats.append(second)
        result=fuse(a,view(second,claim,law,core,seed,event))
    else:
        result=action(a)
    return result,mats

def decide(first,other,claim,law,core,seed,event):
    result,mats=baseline(first,other,claim,law,core,seed,event)
    if veto_claim(mats,claim,result):
        return "U","competing_group_path"
    return result,"baseline"

"""Conditional no-reread REVIEW when a visibly closed inventory has no matching anchor."""
from setup_run import parse,TAGS
import r2,fast7

def absent(mat,claim):
    kind,name,*_=parse(claim)
    names=[r[0] for r in mat[1:]]
    if kind=="group":
        tags={r[1] for r in mat[1:]}
        return mat[0][1]=="group" and tags<=TAGS and name not in tags
    links={r[2] for r in mat[1:]}
    return (mat[0][2]=="link" and len(set(names))==4 and "" not in names and set(names)==links and
            not any(r2.compatible(name,x) for x in names))

def decide(first,other,claim,*args):
    if absent(first,claim):return "U","no_first_read_anchor"
    return fast7.decide(first,other,claim,*args)

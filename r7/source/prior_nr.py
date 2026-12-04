"""Frozen PRIOR-NR loop, with no learned action-policy head loaded."""
import time
import numpy as np
import torch
from torch import nn

def order(q,seed,bank):
    rng=np.random.default_rng(seed+bank*1777+int(q.c["event"][:8],16))
    return list(map(int,rng.permutation(q.m)))

def rollout(q,method,seed,bank,model=None,cached=False,record_states=False):
    start=time.perf_counter();S=lo=0;paid={};path=[];states=[];cols=0;nmac=0;queries=0;tie=order(q,seed,bank)
    while True:
        up,proven=q.proof(S,lo)
        path.append(dict(S=S,lo=lo,up=up,proof=proven,steps=cols,seconds=time.perf_counter()-start,MAC=nmac,net_calls=queries))
        if (proven and method!="EXACT") or S==q.all:break
        if record_states:states.append(S)
        available=[i for i in tie if not S&(1<<i)]
        if model is not None:
            scores=predict(model,q.view(S,lo,paid));g=max(available,key=lambda i:scores[i]);queries+=1;nmac+=mac(model)
        elif method=="PRIOR-NR":g=max(available,key=lambda i:sum(q.pi[j] for j in q.groups[i]))
        elif method in ("ORDERED-NR","EXACT"):g=min(available)
        else:g=available[0]
        hit,features,_=q.verify(g,cached);paid[g]=features;S|=1<<g;lo|=hit;cols+=1
    return path,states

def predict(model,view):
    g,x,present,mask=view
    with torch.no_grad():
        scores=model(*[torch.as_tensor(v,device="cuda").unsqueeze(0) for v in (g,x,present)])[0].cpu().numpy()
    return -scores if model.arm=="CP-COST" else scores

def mac(model):
    mult=1 if model.arm=="DIRECT-COST" else 12
    return mult*sum(m.in_features*m.out_features for m in model.modules() if isinstance(m,nn.Linear))

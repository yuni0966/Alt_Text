"""Small set-valued verifier of source roles; no claim label or hidden row identity enters a feature."""
import numpy as np
from PIL import Image
from ink import shape
from difflib import SequenceMatcher
from functools import lru_cache
from setup_run import ROOT,read

TYPES=("north","south","east","west")

@lru_cache(maxsize=16384)
def sim(a,b):
    return SequenceMatcher(None,a,b,autojunk=False).ratio() if a and b else 0.

def role_features(path,grid,mats):
    xs,ys=grid
    with Image.open(path) as im:
        g=im.convert("L")
        vec={(i,j):shape(g.crop((xs[j]+5,ys[i+1]+5,xs[j+1]-5,ys[i+2]-5)))
             for i in range(4) for j in (0,1,2)}
    def pix(a,b):
        return float(np.sum(vec[a]*vec[b])) if vec[a] is not None and vec[b] is not None else 0.
    def features(left,right,p):
        s0=sim(left[0],right[0]);s1=sim(left[1],right[1])
        cross=max(sim(a,b) for a in left for b in right)
        return [s0,s1,min(s0,s1),cross,float(s0==1),float(s1==1),float(cross==1),
                p,p*p,p*cross]
    edges=[];tags=[]
    for i in range(4):
        link=[m[i+1][2] for m in mats]; tag=[m[i+1][1] for m in mats]
        edges.append([features(link,[m[j+1][0] for m in mats],pix((i,2),(j,0))) for j in range(4)])
        rr=[]
        for name in TYPES:
            p=max([0.]+[pix((i,1),(j,1)) for j in range(4) if i!=j and any(m[j+1][1]==name for m in mats)])
            rr.append(features(tag,[name,name],p))
        tags.append(rr)
    return {"edge":np.asarray(edges),"tag":np.asarray(tags)}

@lru_cache(None)
def parameters():
    return read(ROOT/"private/role_matcher.json")

def allowed(features,mode):
    result={}
    for head,x in features.items():
        params=parameters()[mode][head]
        s=x[:,:,:len(params["w"])]@np.asarray(params["w"])
        result[head]=[set(np.flatnonzero(row.max()-row<=params["gap"]).tolist()) for row in s]
    return result

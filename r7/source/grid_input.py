import numpy as np
from PIL import Image
from setup_run import read

def lines(mask):
    idx=np.flatnonzero(mask)
    if len(idx)==0:
        return []
    return [int(round(float(g.mean()))) for g in np.split(idx,np.flatnonzero(np.diff(idx)!=1)+1)]

def load_view(folder,row,v):
    img=folder/row["images"][v]
    h=row["hashes"][v]
    record=read(folder/"ocr"/(h+".json"))
    if not (record["success"] and record["image_sha256"]==h and record["engine_language"]=="en-US"
            and not record["claim_used"] and not record["private_facts_used"]):
        raise ValueError("OCR identity, permissions or operation mismatch")
    with Image.open(img) as im:
        size=im.size
        dark=np.asarray(im.convert("L"))<110
    xs=lines(dark.sum(0)>.72*size[1]); ys=lines(dark.sum(1)>.72*size[0])
    if size!=(record["width"],record["height"]) or len(xs)!=6 or len(ys)!=6:
        raise ValueError("Image or grid dimensions mismatch")
    bins=[[[] for j in range(5)] for i in range(5)]
    for w in record["words"]:
        x,y,dx,dy=w["bbox_xywh"]
        cx=x+dx/2; cy=y+dy/2
        c=next((j for j in range(5) if xs[j]<cx<xs[j+1]),None)
        r=next((i for i in range(5) if ys[i]<cy<ys[i+1]),None)
        if c is not None and r is not None:
            bins[r][c].append((x,y,w["text"]))
    matrix=[[(" ".join(t for _,_,t in sorted(cell))).strip().lower() for cell in rr] for rr in bins]
    return matrix,(xs,ys),float(record["elapsed_seconds"]),size

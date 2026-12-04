"""Compare two existing cell images for identity. No font, generator layout, or external OCR dictionary."""
import numpy as np
from PIL import Image, ImageFilter

def shape(crop):
    a=255-np.asarray(crop,dtype=np.float32)
    scale=np.percentile(a,99.5)
    if scale<12:return None
    a=np.minimum(a/scale,1.)
    yy,xx=np.where(a>.25)
    if len(xx)<12:return None
    a=a[yy.min():yy.max()+1,xx.min():xx.max()+1]
    width=max(1,round(28*a.shape[1]/a.shape[0]))
    if width>210:return None
    im=Image.fromarray((a*255).astype(np.uint8)).resize((width,28),Image.Resampling.BILINEAR)
    im=im.filter(ImageFilter.GaussianBlur(1.1))
    out=np.zeros((28,216),np.float32)
    out[:,2:2+width]=np.asarray(im,dtype=np.float32)
    norm=np.linalg.norm(out)
    return out/norm if norm else None

class Frame:
    def __init__(self,path,grid):
        self.path=path;self.grid=grid;self.vectors=None;self.mapping=None

    def matches(self):
        if self.mapping is not None:return self.mapping
        xs,ys=self.grid
        with Image.open(self.path) as source:
            gray=source.convert("L")
            vectors={(i,j):shape(gray.crop((xs[j]+5,ys[i+1]+5,xs[j+1]-5,ys[i+2]-5)))
                     for i in range(4) for j in (0,1,2)}
        def score(a,b):
            x,y=vectors[a],vectors[b]
            return -1. if x is None or y is None else float(np.sum(x*y))
        def best(p,others):
            ranked=sorted(((score(p,z),z[0]) for z in others),reverse=True)
            if ranked[0][0]>=.90 and ranked[0][0]-ranked[1][0]>=.05:return ranked[0][1]
            return None
        edges=[best((i,2),[(j,0) for j in range(4)]) for i in range(4)]
        tags=[best((i,1),[(j,1) for j in range(4) if i!=j]) for i in range(4)]
        # Mutual matching is required when assigning a tag between two row cells.
        tags=[j if j is not None and tags[j]==i else None for i,j in enumerate(tags)]
        self.mapping=(edges,tags)
        return self.mapping

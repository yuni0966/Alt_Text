"""Stage3 finite shared task. No model imports; independent numeric/symbolic G.

Source range: embedded directed relational graph, binary node attributes; S/R only.
All old native ND/CF semantics remain in the independent native regression branch.
"""
import itertools,hashlib,json,random,collections,math
import numpy as np
NMAX=6;MMAX=12;RESULTS=('S','R','ND','CF');SENSORS=('SINGLE','PAIR','LOCAL_PARITY','GLOBAL_PARITY')
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def graph(n,kind):
 if kind=='CYCLE':return tuple((i+1)%n for i in range(n))
 if kind=='STRIDE2':return tuple((i+2)%n for i in range(n))
 if kind=='STAR':return tuple(0 if i else n-1 for i in range(n))
 if kind=='PAIRS':return tuple(i+1 if i%2==0 and i+1<n else i-1 if i%2 else i for i in range(n))
 if kind=='AFFINE':return tuple((2*i+1)%n for i in range(n))
 if kind=='FORK':return tuple(min(n-1,i+2) if i<n//2 else max(0,i-2) for i in range(n))
 raise ValueError(kind)
def reflected(g):n=len(g);return tuple(n-1-g[n-1-i] for i in range(n))
def canonical(n,g,w):
 return min((tuple(reflected(g) if r else g),tuple((1-b if f else b) for b in (w[::-1] if r else w))) for r,f in itertools.product((False,True),repeat=2))
def roots():
 d={}
 for n in (3,4,5,6):
  for kind in ('CYCLE','STRIDE2','STAR','PAIRS','AFFINE','FORK'):
   g=graph(n,kind)
   for w in itertools.product((0,1),repeat=n):
    cg,cw=canonical(n,g,w);key=(n,cg,cw)
    d.setdefault(key,dict(n=n,graph=cg,world=cw,kinds=set()))['kinds'].add(kind)
 out=[]
 for key,v in sorted(d.items()):v['kinds']=sorted(v['kinds']);v['root']=digest(dict(n=v['n'],graph=v['graph'],world=v['world']));out.append(v)
 return out
def allowed(c):
 n=c['n'];pos=set()
 for a in c['roi']:
  for shift in ((0,) if c['registered'] else (-1,0,1)):pos.add(min(n-1,max(0,a+shift)))
 return tuple(2*a+f for a in sorted(pos) for f in ((0,1) if c['interference'] else (0,)))
def prior_true(c,ood=False):
 n=c['n'];anchor=np.array([.15,.70,.15]) if n==3 and c['sensor']=='SINGLE' else np.array([.1+math.exp(-((i-(n-1)/2)/(n/2))**2) for i in range(n)])
 anchor=anchor*np.array([i in c['roi'] for i in range(n)]);anchor/=anchor.sum();p=np.zeros(MMAX)
 shifts=((0,1.),) if c['registered'] else ((-1,.125),(0,.75),(1,.125))
 flips=((0,1.),) if not c['interference'] else ((0,.65 if ood else .90),(1,.35 if ood else .10))
 for a in c['roi']:
  for s,ps in shifts:
   for f,pf in flips:p[2*min(n-1,max(0,a+s))+f]+=anchor[a]*ps*pf
 assert abs(p.sum()-1)<1e-12;return p
def field_masks(c,k):
 a,f=divmod(k,2);g=c['graph'];sensor=c['sensor'];m=[(1<<a,f)]
 m.append((1<<g[a],f) if sensor!='SINGLE' else None)
 if sensor=='GLOBAL_PARITY':m.append(((1<<c['n'])-1,0))
 elif sensor=='LOCAL_PARITY':
  mask=0
  for j in set((a,g[a],g[g[a]])):mask|=1<<j
  m.append((mask,0))
 else:m.append(None)
 return tuple(m+[None,None])
def nominal_render(c,w,k):
 # Independent direct indexed implementation, not the symbolic masks below.
 a,f=divmod(k,2);sensor=c['sensor'];g=c['graph'];v0=w[a]^f;v1=(w[g[a]]^f) if sensor!='SINGLE' else 2
 v2=(sum(w)%2 if sensor=='GLOBAL_PARITY' else sum(w[j] for j in set((a,g[a],g[g[a]])))%2 if sensor=='LOCAL_PARITY' else 2)
 return (v0,v1,v2,2,2,0)
def polarity(c):
 # An unknown finite field decoder for L; public exact program for E.
 if c['sensor']=='SINGLE':return (0,0,0)
 rng=random.Random(3302333+c['n']*127+SENSORS.index(c['sensor'])*31)
 return tuple(rng.randrange(2) for _ in range(3))
def render(c,w,k):
 o=nominal_render(c,w,k);p=polarity(c)
 return tuple(v^p[i] if i<3 and v!=2 else v for i,v in enumerate(o))
def parity(mask,w):return sum(b for i,b in enumerate(w) if (mask>>i)&1)%2
def legal(c,w):return all(parity(mask,w)==rhs for mask,rhs in c['constraints'])
def worlds(c):return tuple(w for w in itertools.product((0,1),repeat=c['n']) if legal(c,w))
def fact(w,q):
 vals=[w[i] for i in q['cells']];kind=q['kind']
 if kind=='ALL_VALUE':return 'S' if all(v==q['value'] for v in vals) else 'R'
 value=vals[0] if kind=='VALUE' else int(all(v==vals[0] for v in vals)) if kind=='EQ' else int(all(vals)) if kind=='AND' else sum(vals)%2
 return 'S' if value==q['value'] else 'R'
def symbolic_render(c,w,k):
 p=polarity(c)
 return tuple(2 if x is None else parity(x[0],w)^x[1]^(p[i] if i<3 else 0) for i,x in enumerate(field_masks(c,k)))+(0,)
def rref(constraints,n):
 rows=[]
 for mask,rhs in constraints:
  for pm,pb,pivot in rows:
   if mask>>pivot&1:mask^=pm;rhs^=pb
  if mask:
   pivot=(mask&-mask).bit_length()-1
   rows=[(pm^mask,pb^rhs,pv) if pm>>pivot&1 else (pm,pb,pv) for pm,pb,pv in rows];rows.append((mask,rhs,pivot));rows.sort(key=lambda x:x[2])
  else:assert rhs==0
 return tuple(rows)
def signature(c,k):
 basis=rref(c['constraints'],c['n']);out=[]
 for x in field_masks(c,k):
  if x is None:out.append(None);continue
  a,b=x
  for mask,rhs,pivot in basis:
   if a>>pivot&1:a^=mask;b^=rhs
  out.append((a,b))
 return tuple(out)
def measurement_groups(c):
 d={}
 for k in allowed(c):d.setdefault(signature(c,k),[]).append(k)
 return tuple(tuple(v) for v in d.values())
def cost_matrix():
 return np.array([[(i//2-j//2)**2+(i%2-j%2)**2 for j in range(MMAX)] for i in range(MMAX)],dtype=np.float64)
COST=cost_matrix()
def complete(c):return c.get('candidate_complete',True) and c.get('search_complete',True) and c.get('input_status','VALID')=='VALID'
def action(gamma,valid=True):
 if not valid:return 'REVIEW'
 if set(gamma)=={'S'}:return 'ACCEPT'
 if set(gamma)=={'R'}:return 'REJECT_WITH_EVIDENCE'
 return 'REVIEW'
def source_label(c,q,actual):return fact(actual,q)
def make_parent(root,role,ordinal,view='base'):
 basew=root['world'];baseg=root['graph'];n=root['n'];out=[];labels=[]
 for pair in range(4):
  coin=int(root['root'][:8],16);flip=bool((coin>>pair)&1);mirror=bool((coin>>(pair+4))&1);w=tuple((1-b if flip else b) for b in (basew[::-1] if mirror else basew));g=reflected(baseg) if mirror else baseg
  constraints=[];kindc=ordinal%3
  if kindc==1:constraints=[((1<<0)|(1<<(n-1)),w[0]^w[-1])]
  if kindc==2:constraints=[((1<<n)-1,sum(w)%2)]
  sensor=SENSORS[pair];roi=(0,) if pair==0 else (0,1) if pair==1 else (n//2,) if pair==2 else tuple(range(n))
  c=dict(n=n,graph=list(g),sensor=sensor,roi=roi,registered=pair<2,interference=pair==3,constraints=constraints,parent=root['root'],role=role,input_status='VALID',candidate_complete=True,search_complete=True)
  capture=dict(c)
  if view=='undeclared_flip' and pair<2:capture['interference']=True
  pp=prior_true(capture,ood=view in ('prior_shift','joint_shift','undeclared_flip'));rng=np.random.default_rng(3302007+ordinal*1009+pair*97);k=int(rng.choice(MMAX,p=pp));o=render(capture,w,k)
  c['observation']=o;c['words']=[list(v) for v in worlds(c)];full=list(c['words'])
  compat=[any(render(c,v,j)==o for j in allowed(c)) for v in full];actual_compat=[any(render(capture,v,j)==o for j in allowed(capture)) for v in full]
  qcells=[0] if pair==0 else sorted(set((0,g[0]))) if pair==1 else [0,n-1] if pair==2 else list(range(n));qkind=('VALUE','EQ','AND','PARITY')[pair]
  for value in (0,1):
   r=dict(c,query=dict(kind=qkind,cells=qcells,value=value),event=digest(dict(root=root['root'],pair=pair,value=value,role=role,view=view)))
   gamma=sorted({fact(tuple(v),r['query']) for v,b in zip(full,actual_compat) if b});declared_gamma=sorted({fact(tuple(v),r['query']) for v,b in zip(full,compat) if b});known=True
   if ordinal%10==0 and pair==3:
    r['words']=full[:max(1,len(full)//2)];r['candidate_complete']=value!=0;r['search_complete']=value!=1
   m=[compat[full.index(v)] for v in r['words']]
   label=dict(event=r['event'],parent=root['root'],family=f'n{n}:{root["kinds"][0]}',role=role,view=view,actual_world=list(w),capture_state=k,m=m,m_known=[known]*len(m),gamma=[int(y in gamma) for y in RESULTS],gamma_known=[known and complete(r)]*2+[False,False],true_gamma=gamma,declared_gamma=declared_gamma,source_result=fact(w,r['query']),structural_complete=complete(r),rectangles=[],observation_ambiguity=len(gamma)>1,model_mismatch=view=='undeclared_flip',candidate_insufficient=not r['candidate_complete'],search_incomplete=not r['search_complete'],supported_results=['S','R'])
   out.append(r);labels.append(label)
 return out,labels

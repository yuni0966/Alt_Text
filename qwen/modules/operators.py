"""v0.2 candidate-specific computation. No historical parameter imports."""
import itertools
import math
import torch
from torch import nn
from torch.nn import functional as F
from .semantic import mlp, transformer

class MemoryInjection(nn.Module):
    def __init__(self,hidden,d=256):
        super().__init__();self.query=nn.Linear(hidden,d);self.norm=nn.LayerNorm(d)
        self.attention=nn.MultiheadAttention(d,4,batch_first=True);self.output=nn.Linear(d,hidden,bias=False)
        nn.init.zeros_(self.output.weight)
    def forward(self,h,memory):
        q=self.norm(self.query(h.float()))
        a=self.attention(q,memory,memory,need_weights=False)[0]
        return h+self.output(a).to(h.dtype)

class PlanMemory(nn.Module):
    def __init__(self,hidden,max_blocks=8,max_packets=32):
        super().__init__();self.block=nn.Embedding(max_blocks,64);self.mode=nn.Embedding(4,64)
        self.identity=nn.Embedding(max_packets,32);self.encode=mlp(384+160,384,256)
        self.sites=nn.ModuleList([MemoryInjection(hidden) for _ in range(2)])
    def memory(self,q,plan):
        g=torch.tensor(plan['assignments'],device=q.device);m=torch.tensor(plan['modes'],device=q.device)
        if len(q)!=len(g) or len(q)>self.identity.num_embeddings:raise ValueError('Plan memory source identity mismatch')
        return self.encode(torch.cat((q,self.block(g),self.mode(m[g]),self.identity(torch.arange(len(q),device=q.device))),-1))[None]

class RequestMemory(nn.Module):
    OPS=('RETRACT','PROVIDE','REQUIRE','PRESERVE','BIND')
    def __init__(self,hidden):
        super().__init__();from .semantic import ContextSource
        self.writer_context_projection=ContextSource(hidden,256,4)
        self.operation=nn.Embedding(5,32);self.anchor=nn.Embedding(8,32)
        self.role=nn.Embedding(8,32);self.status=nn.Linear(2,32)
        self.encode=mlp(384,384,256);self.sites=nn.ModuleList([MemoryInjection(hidden) for _ in range(2)])
    def memory(self,q,request):
        items=[]
        for r in request:
            idx=r['packet_index']
            if not 0<=idx<len(q):raise ValueError('Request references absent source packet')
            items.append(torch.cat((q[idx],self.operation.weight[self.OPS.index(r['op'])],
                self.anchor.weight[r['anchor']],self.role.weight[r.get('role',0)],
                self.status(q.new_tensor([r.get('confidence',0.),r.get('unresolved',False)])))))
        if not items:raise ValueError('No request; KEEP is handled outside the Writer')
        return self.encode(torch.stack(items))[None]

class RICCSelector(nn.Module):
    def __init__(self,d=256):
        super().__init__();self.feature=mlp(1024+8,d,d)
        self.local=mlp(d,d,1);self.edge=mlp(d*3+4,d,1)
        self.set_encoder=transformer(d,4,2);self.source_cross=nn.MultiheadAttention(d,4,batch_first=True)
        self.whole=mlp(d*2,d,1);self.effect=mlp(d*2,d,1);self.interaction=mlp(d*3,d,1)
    def encode(self,features,states):return self.feature(torch.cat((features,states),-1)).mean(0)
    def forward(self,u,source,binding_features,edit_cost=0.):
        # u contains candidates from ONE complete actual answer, never a union of
        # mutually exclusive alternatives. Binding factors retain candidate identity.
        local=self.local(u).sum()/max(1,len(u));edges=u.new_zeros(())
        for i,j in itertools.combinations(range(len(u)),2):
            edges=edges+self.edge(torch.cat((u[i],u[j],u[i]*u[j],binding_features[i,j]))).squeeze()
        edges=edges/max(1,len(u)*(len(u)-1)//2)
        h=self.set_encoder(u[None]);v=self.source_cross(h,source[None],source[None],need_weights=False)[0]
        whole=self.whole(torch.cat((h.mean(1),v.mean(1)),-1)).squeeze()
        pooled=h[0].mean(0).expand(len(source),-1)
        delta=self.effect(torch.cat((pooled,source),-1)).squeeze(-1)
        return dict(energy=local+edges+whole+float(edit_cost),effect=delta,local=local,edges=edges,whole=whole)
    def pair_effect(self,a,b,source):
        return self.interaction(torch.cat((a.expand_as(source),b.expand_as(source),source),-1)).squeeze(-1)

class ContrastPredictor(nn.Module):
    def __init__(self):
        super().__init__();self.types=nn.Embedding(4,64);self.predict=mlp(384*2+64,384,384)
        self.applicability=mlp(384*2+64,192,1)
    def forward(self,q):
        x=torch.cat((q[:,None].expand(-1,4,-1),q.mean(0)[None,None].expand(len(q),4,-1),
                     self.types.weight[None].expand(len(q),-1,-1)),-1)
        return self.predict(x),self.applicability(x).squeeze(-1)

class RRCE(nn.Module):
    """One fused rank-64 mixed difference per selected 7B hidden position."""
    def __init__(self,hidden):
        super().__init__();self.hidden=hidden
        self.hidden_projection=nn.Linear(hidden,128);self.q_projection=nn.Linear(384,128)
        self.route=mlp(128*2+384+9,256,1);self.noop=mlp(128+384,192,1)
        self.action=mlp(128+384,256,128);self.action_types=nn.Linear(128,8)
        self.reference_action=nn.Parameter(torch.zeros(128))
        self.contrast_weights=mlp(128+384+9,192,4)
        self.gate=mlp(128+384,128,1)
        self.input=nn.Linear(hidden,64,bias=False);self.rel=nn.Linear(384,64);self.act=nn.Linear(128,64)
        self.output=nn.Linear(64,hidden,bias=False);nn.init.zeros_(self.output.weight)
    def forward(self,h,q,receipt,text_state,contrast,applicability,force_route=None,reverse_relation=False):
        # h [T,H], receipt [T,N,9] includes five states plus independent errors.
        hp=self.hidden_projection(h.float());T=len(h);N=len(q)
        ctx=torch.cat((hp,text_state),-1);qp=self.q_projection(q)[None].expand(T,-1,-1)
        rx=torch.cat((hp[:,None].expand(-1,N,-1),qp,text_state[:,None].expand(-1,N,-1),receipt),-1)
        logits=self.route(rx).squeeze(-1);route=logits.sigmoid()*(1-self.noop(ctx).sigmoid())
        if force_route is not None:route=force_route.to(route).expand_as(route)
        # No packet-role argmax or fabricated combined fact. All source packets
        # stay separate; only the independently computed control increments sum.
        cc=torch.cat((hp[:,None].expand(-1,N,-1),text_state[:,None].expand(-1,N,-1),receipt),-1)
        cw=self.contrast_weights(cc).softmax(-1)*applicability.sigmoid()[None]
        support=cw.sum(-1);cw=cw/support.unsqueeze(-1).clamp_min(1e-6)
        qminus=torch.einsum('tnc,ncd->tnd',cw,contrast)
        dr=self.rel(q)[None]-self.rel(qminus)
        if reverse_relation:dr=-dr
        action=self.action(ctx);da=self.act(action)-self.act(self.reference_action)
        normalized=h.float()*torch.rsqrt(h.float().pow(2).mean(-1,keepdim=True)+1e-6)
        xi=self.input(normalized)[:,None]*dr*da[:,None]
        weights=route*support;weights=weights/weights.sum(-1,keepdim=True).clamp_min(1.)
        delta=self.gate(ctx).sigmoid()*self.output((weights[:,:,None]*xi).sum(1))
        updated=h+delta.to(h.dtype)
        return updated,dict(route_logits=logits,route_weights=route,action_logits=self.action_types(action),
             gate=self.gate(ctx).sigmoid(),delta_rms=delta.square().mean(-1).sqrt(),
             actual_bf16_delta_rms=(updated-h).float().square().mean(-1).sqrt(),contrast_support=support)

def validate_plan(plan,n,k):
    a=plan.get('assignments',[]);m=plan.get('modes',[])
    if not 1<=k<=n:raise ValueError('Task outside supported K <= N plan domain')
    if len(a)!=n or set(a)!=set(range(k)):raise ValueError('Every required packet needs a position and every block must be nonempty')
    if len(m)!=k or any(type(v)is not int or not 0<=v<4 for v in m):raise ValueError('Invalid hard modes')
    return plan

class SAGRPlanner(nn.Module):
    """Normalized unary, pair, sparse triple, directed cross-block and global factors."""
    def __init__(self,max_blocks=8):
        super().__init__();d=256;self.planner_projection=nn.Linear(384,d);self.task_projection=nn.Linear(384,d)
        self.block=nn.Embedding(max_blocks,d);self.mode=nn.Embedding(4,d)
        self.global_risks=nn.Parameter(torch.randn(5,d)*.02)
        self.base=mlp(d*2,d,1);self.unary=mlp(d*4,d,1);self.mode_factor=mlp(d*3,d,1)
        self.pair=mlp(d*5,d,1);self.triple_phi=mlp(d,d,d);self.triple=mlp(d*3,d,1)
        self.cross=mlp(d*5+1,d,1);self.whole_encoder=transformer(d,4,2)
        self.whole_cross=nn.MultiheadAttention(d,4,batch_first=True);self.whole=mlp(d*2,d,1)
    def forward(self,x,P,V,task):
        x=self.planner_projection(x);t=self.task_projection(task);n,k=P.shape;d=x.shape[-1]
        risks=torch.cat((x,self.global_risks),0);nr=len(risks);mode=self.mode.weight
        def cat(*vs):return torch.cat([v.expand(nr,-1) if v.ndim==1 else v for v in vs],-1)
        e=self.base(cat(risks,t)).squeeze(-1)
        unary=[]
        for i in range(n):
            for b in range(k):unary.append(self.unary(cat(x[i],self.block.weight[b],t,risks)).squeeze(-1)*P[i,b])
        e=e+sum(unary)/n
        occupancy=1-(1-P).prod(0)
        mf=[]
        for b in range(k):
            for m in range(4):mf.append(self.mode_factor(cat(self.block.weight[b],mode[m],risks)).squeeze(-1)*V[b,m]*occupancy[b])
        e=e+sum(mf)/k
        pairterms=[]
        for i,j in itertools.combinations(range(n),2):
            for m in range(4):
                f=self.pair(cat(x[i]+x[j],x[i]*x[j],abs(x[i]-x[j]),mode[m],risks)).squeeze(-1)
                pairterms.append(f*(P[i]*P[j]*V[:,m]).sum())
        if pairterms:e=e+sum(pairterms)/max(1,math.comb(n,2))
        triples=list(itertools.combinations(range(n),3))[:64]
        for i,j,l in triples:
            sx=self.triple_phi(x[[i,j,l]]).sum(0)
            for m in range(4):e=e+self.triple(cat(sx,mode[m],risks)).squeeze(-1)*(P[i]*P[j]*P[l]*V[:,m]).sum()/len(triples)
        cross=[]
        for i in range(n):
            for j in range(n):
                if i==j:continue
                for order in (-1.,1.):
                    weights=P.new_zeros((4,4))
                    for a in range(k):
                        for b in range(k):
                            if (b-a)*order>0:weights=weights+P[i,a]*P[j,b]*V[a,:,None]*V[b,None,:]
                    for m in range(4):
                        for z in range(4):
                            inp=torch.cat((cat(x[i],x[j],mode[m],mode[z],risks),P.new_full((nr,1),order)),-1)
                            cross.append(self.cross(inp).squeeze(-1)*weights[m,z])
        if cross:e=e+sum(cross)/max(1,n*(n-1))
        softmode=P@V@mode;softblock=P@self.block.weight[:k]
        tokens=self.whole_encoder((x+softmode+softblock)[None])
        summary=self.whole_cross(risks[None],tokens,tokens,need_weights=False)[0][0]
        e=e+self.whole(torch.cat((risks,summary),-1)).squeeze(-1)
        return e
    def infer_joint(self,x,k,task,iterations=5):
        n=len(x);validate_plan(dict(assignments=[i%k for i in range(n)],modes=[0]*k),n,k)
        device=x.device;P=torch.full((n,k),1/k,device=device);V=torch.full((k,4),.25,device=device)
        # Deterministic unequal starts avoid symmetry pinning; no new random seeds.
        P=(P+F.one_hot(torch.arange(n,device=device)%k,k)*.1);P=P/P.sum(-1,keepdim=True)
        trace=[]
        def energy(p,v):
            r=self(x,p,v,task).sigmoid();return 2*r[n]+r[:n].sum()+r[n+1:n+4].sum()+.1*r[-1]+2*(1-p).prod(0).sum()
        with torch.enable_grad():
            for _ in range(iterations):
                P=P.detach().requires_grad_();V=V.detach().requires_grad_();e=energy(P,V)
                gp,gv=torch.autograd.grad(e,(P,V));eta=.5
                for _attempt in range(5):
                    pp=(P.clamp_min(1e-8).log()-eta*gp).softmax(-1);vv=(V.clamp_min(1e-8).log()-eta*gv).softmax(-1)
                    if float(energy(pp,vv).detach())<=float(e.detach())+1e-6:break
                    eta*=.5
                trace.append(dict(energy=float(e.detach()),step_size=eta,P=P.detach().cpu().tolist(),V=V.detach().cpu().tolist()))
                P,V=pp,vv
        assignments=P.argmax(-1).tolist();modes=V.argmax(-1).tolist()
        # Repair an empty hard block by minimum learned complete-plan risk change.
        for missing in set(range(k))-set(assignments):
            candidates=[]
            for i,a in enumerate(assignments):
                if assignments.count(a)<2:continue
                aa=assignments.copy();aa[i]=missing
                for mm in range(4):
                    modes2=modes.copy();modes2[missing]=mm
                    score=float(energy(F.one_hot(torch.tensor(aa,device=device),k).float(),F.one_hot(torch.tensor(modes2,device=device),4).float()).detach())
                    candidates.append((score,aa,modes2))
            if not candidates:raise ValueError('No legal nonempty hardening')
            _,assignments,modes=min(candidates,key=lambda z:z[0])
        proposals=[dict(assignments=assignments,modes=modes)]
        for reverse in (False,True):
            aa=[min(k-1,i*k//n) for i in range(n)]
            if reverse:aa=[k-1-a for a in aa]
            for mode_id in (0,1,2):proposals.append(dict(assignments=aa,modes=[mode_id]*k))
        unique=[]
        for p in proposals:
            validate_plan(p,n,k)
            if p not in unique:unique.append(p)
        scored=[]
        with torch.no_grad():
            for p in unique[:8]:
                r=self(x,F.one_hot(torch.tensor(p['assignments'],device=device),k).float(),F.one_hot(torch.tensor(p['modes'],device=device),4).float(),task).sigmoid()
                # Lexicographic core then organization: shorter output never offsets
                # a higher predicted semantic risk.
                scored.append((float(r[n]+r[:n].mean()),float(r[n+1:n+4].sum()),p,r.cpu().tolist()))
        best=min(scored,key=lambda z:(z[0],z[1]))
        return best[2],dict(trajectory=trace,proposals=[dict(plan=s[2],risk=s[3]) for s in scored],triple_clip=max(0,math.comb(n,3)-64))

"""Independent A/C full-text Readers and B causal Observer; no JSON inference.

Source features and visible-text features meet only after their separate encoders.
Reference binding sees only visible text. No head receives expected plan/Gold IDs.
"""
from itertools import combinations
import math
import torch
from torch import nn
from torch.nn import functional as F

ADEQUACY=('FULL','PARTIAL','ABSENT','AMBIGUOUS')
RECEIPT=('UNMENTIONED','PENDING','PARTIAL','REALIZED','AMBIGUOUS')
ERRORS=('OBJECT_SET','ROLE_DIRECTION','CONDITION_SCOPE','QUANTITY_UNIT','NEGATION','MODALITY','SOURCE_UNKNOWN','RULE_INSTANCE','OTHER')
SUPPORT=('ENTAILED','CONTRADICTED','NOT_SUPPORTED','UNREADABLE')
MODES=('SEPARATE','CONTRAST','CONDITION_FIRST','SHARED_QUALIFIER')

def mlp(a,b,c): return nn.Sequential(nn.Linear(a,b),nn.GELU(),nn.Linear(b,c))
def transformer(d,heads,layers):
    return nn.TransformerEncoder(nn.TransformerEncoderLayer(d,heads,d*4,dropout=.05,
        batch_first=True,norm_first=True,activation='gelu'),layers,enable_nested_tensor=False)

class ContextSource(nn.Module):
    """Attended packet span + packet final contextual state + global context."""
    def __init__(self,hidden,d=384,heads=6):
        super().__init__(); self.d=d
        self.projection=nn.Sequential(nn.Linear(hidden,d),nn.LayerNorm(d))
        self.encoder=transformer(d,heads,2);self.pool=nn.Linear(d,1)
        self.combine=nn.Sequential(nn.Linear(d*3,d),nn.LayerNorm(d))
    def forward(self,h,packet_masks):
        x=self.encoder(self.projection(h.float()))[0]; q=[]
        for mask in packet_masks:
            idx=mask.nonzero(as_tuple=False).flatten()
            if not len(idx):raise ValueError('A complete obligation has no contextual source span')
            sx=x[idx]; a=self.pool(sx).softmax(dim=0)
            q.append(self.combine(torch.cat(((sx*a).sum(0),sx[-1],x[-1]),dim=-1)))
        return torch.stack(q)

class TextBindings(nn.Module):
    """Span proposals, typed DeepSets support sets, explicit NULL/MULTI.

    Candidate spans come from predicted token roles at inference; exact training
    spans supply supervision, never runtime Gold bindings. Overflow remains unknown.
    """
    def __init__(self,d):
        super().__init__();self.roles=nn.Linear(d,7) # other/reference/provider + 4 semantic span types
        self.span_type=nn.Embedding(7,d);self.phi=mlp(d*2,d,d)
        self.score=mlp(d*3,d,1);self.special=nn.Linear(d,2)
    def sets(self,x,reference,providers,provider_types=None):
        r=x[reference[0]:reference[1]].mean(0)
        if reference[1]<=reference[0]:raise ValueError('Empty reference')
        p=[x[a:b].mean(0) for a,b in providers]
        sets=[c for k in range(1,min(3,len(p))+1) for c in combinations(range(len(p)),k)]
        types=provider_types or [2]*len(p)
        logits=[]
        for group in sets:
            s=sum(self.phi(torch.cat((p[i],self.span_type.weight[types[i]]))) for i in group)
            logits.append(self.score(torch.cat((r,s,r*s))).squeeze(-1))
        logits=torch.cat((torch.stack(logits) if logits else x.new_empty(0),self.special(r)))
        return logits, [list(z) for z in sets]+['NULL','MULTI_READING']
    def proposals(self,x,max_spans=12):
        pred=self.roles(x).softmax(-1); labels=pred.argmax(-1).tolist(); groups=[]
        i=0
        while i<len(labels):
            if labels[i]==0:i+=1;continue
            j=i+1
            while j<len(labels) and labels[j]==labels[i]:j+=1
            if float(pred[i:j,labels[i]].mean())>=.6:groups.append((i,j,labels[i]))
            i=j
        overflow=len(groups)>max_spans;groups=groups[:max_spans]
        refs=[(a,b) for a,b,k in groups if k==1]; providers=[(a,b) for a,b,k in groups if k!=1]
        result=[]
        for r in refs:
            logits,sets=self.sets(x,r,providers)
            probs=logits.softmax(-1);v,i=probs.max(0)
            result.append(dict(reference=r,providers=providers,sets=sets,probabilities=probs.detach().cpu().tolist(),
                selected=sets[int(i)] if float(v)>=.7 and not overflow else 'UNRESOLVED',confidence=float(v),overflow=overflow))
        return result

class RelationHeads(nn.Module):
    """Shared implementation only; every candidate owns independent parameters."""
    def __init__(self,d,states=4,max_blocks=8,causal=False):
        super().__init__();self.d=d;self.max_blocks=max_blocks;self.causal=causal
        self.cross=nn.ModuleList([nn.MultiheadAttention(d,4 if d==256 else 6,batch_first=True) for _ in range(2)])
        self.norms=nn.ModuleList([nn.LayerNorm(d) for _ in range(2)])
        self.adequacy=mlp(d*4,d,states);self.conflict=mlp(d*4,d,1)
        self.unsupported=mlp(d*4,d,1);self.error=mlp(d*4,d,len(ERRORS))
        self.evidence_q=nn.Linear(d,d);self.evidence_t=nn.Linear(d,d);self.null=mlp(d*4,d,1)
        self.actual_block=mlp(d*4,d,max_blocks+3) # NULL/MULTI/AMBIGUOUS after block slots
        self.edit_effect=mlp(d*4,d,1)
        self.claim_cross=nn.MultiheadAttention(d,4 if d==256 else 6,batch_first=True)
        self.claim_support=mlp(d*4,d,5 if causal else 4)
        self.residual=mlp(d*2,d,1);self.whole=mlp(d*2,d,1)
        self.answer_complete=mlp(d*2,d,1);self.continue_head=mlp(d*2,d,1)
        self.mode=nn.Linear(d,5) # 4 modes + ambiguous
        self.binding=TextBindings(d)
        self.relation_pair=mlp(d*4,d,3) # equivalent / non-equivalent / unresolved
    def forward(self,q,x,clauses,blocks):
        v=q.unsqueeze(0)
        for a,n in zip(self.cross,self.norms):v=n(v+a(v,x.unsqueeze(0),x.unsqueeze(0),need_weights=False)[0])
        v=v[0];z=torch.cat((q,v,q*v,q-v),-1)
        global_z=torch.cat((q.mean(0),x[-1] if self.causal else x.mean(0)),-1)
        claim=torch.stack([x[a:b].mean(0) for a,b in clauses])
        cv=self.claim_cross(claim.unsqueeze(0),q.unsqueeze(0),q.unsqueeze(0),need_weights=False)[0][0]
        cz=torch.cat((claim,cv,claim*cv,claim-cv),-1)
        return dict(adequacy=self.adequacy(z),conflict=self.conflict(z).squeeze(-1),
            unsupported=self.unsupported(z).squeeze(-1),errors=self.error(z),
            evidence=self.evidence_q(q)@self.evidence_t(x).T/math.sqrt(self.d),evidence_null=self.null(z).squeeze(-1),
            actual_block=self.actual_block(z),edit_effect=self.edit_effect(z).squeeze(-1),
            claims=self.claim_support(cz),residual=self.residual(global_z).squeeze(-1),whole=self.whole(global_z).squeeze(-1),
            complete=self.answer_complete(global_z).squeeze(-1),continue_=self.continue_head(global_z).squeeze(-1),
            modes=torch.stack([self.mode(x[a:b].mean(0)) for a,b in blocks]),token_roles=self.binding.roles(x),
            source_relation=self.relation_pair(z),features=z,text=x,source=q)

class FullTextReader(nn.Module):
    def __init__(self,hidden,candidate):
        super().__init__();self.candidate=candidate
        self.text_projection=nn.Sequential(nn.Linear(hidden,256),nn.LayerNorm(256))
        self.block_positions=nn.Embedding(9,256)
        self.text_encoder=transformer(256,4,2)
        # A's source path is Reader-adapted; C's is frozen-base contexts and its
        # own S-trained source_encoder, exactly as their different designs specify.
        self.source_encoder=ContextSource(hidden,256,4) if candidate=='A' else ContextSource(hidden,384,6)
        self.source_query=nn.Identity() if candidate=='A' else nn.Linear(384,256)
        self.heads=RelationHeads(256)
    def forward(self,h_y,h_s,packet_masks,clauses,blocks,block_ids):
        x=self.text_projection(h_y.float())[0]+self.block_positions(block_ids.clamp_max(8))
        x=self.text_encoder(x.unsqueeze(0))[0]
        q=self.source_query(self.source_encoder(h_s,packet_masks))
        return self.heads(q,x,clauses,blocks)

class CausalBlock(nn.Module):
    """Identical full and incremental causal calculations, with per-stream cache."""
    def __init__(self,d=384,heads=6):
        super().__init__();self.d=d;self.heads=heads;self.n1=nn.LayerNorm(d);self.n2=nn.LayerNorm(d)
        self.qkv=nn.Linear(d,3*d);self.out=nn.Linear(d,d);self.ff=mlp(d,4*d,d)
    def forward(self,x,cache=None):
        n=self.n1(x);q,k,v=self.qkv(n).chunk(3,-1)
        def shape(a):return a.view(a.shape[0],a.shape[1],self.heads,self.d//self.heads).transpose(1,2)
        q,k,v=map(shape,(q,k,v));past=0
        if cache is not None:
            pk,pv=cache;past=pk.shape[2];k=torch.cat((pk,k),2);v=torch.cat((pv,v),2)
        qi=torch.arange(q.shape[2],device=x.device)+past;ki=torch.arange(k.shape[2],device=x.device)
        mask=ki.unsqueeze(0)<=qi.unsqueeze(1)
        a=F.scaled_dot_product_attention(q,k,v,attn_mask=mask,dropout_p=0.)
        x=x+self.out(a.transpose(1,2).reshape_as(x));x=x+self.ff(self.n2(x))
        return x,(k,v)

class PrefixObserver(nn.Module):
    def __init__(self,hidden,max_tokens=2048):
        super().__init__();self.max_tokens=max_tokens
        self.semantic_source=ContextSource(hidden,384,6)
        self.input_projection=nn.Linear(hidden,384);self.position=nn.Embedding(max_tokens,384)
        self.layers=nn.ModuleList([CausalBlock() for _ in range(4)])
        self.heads=RelationHeads(384,states=5,causal=True)
    def text(self,embeddings,cache=None):
        past=cache[0][0].shape[2] if cache else 0;T=embeddings.shape[1]
        if past+T>self.max_tokens:raise ValueError('Observer length overflow; no silent text eviction')
        x=self.input_projection(embeddings.float())+self.position(torch.arange(past,past+T,device=embeddings.device))
        new=[]
        for i,layer in enumerate(self.layers):
            x,c=layer(x,cache[i] if cache else None);new.append(c)
        return x,new
    def forward(self,embeddings,h_source,packet_masks,clauses,blocks):
        x,_=self.text(embeddings);q=self.semantic_source(h_source,packet_masks)
        return self.heads(q,x[0],clauses,blocks)

def semantic_loss(pred,labels,heads):
    """Normalize each supervised task separately. Unknown never becomes negative."""
    if not labels:raise ValueError('No applicable semantic labels; refusing empty update')
    terms={};counts={};device=pred['adequacy'].device
    def add(name,logits,key,kind='ce',weight=1.):
        data=labels.get(key)
        if not data:return
        y=torch.as_tensor(data['values'],device=device,dtype=torch.long if kind=='ce' else torch.float)
        w=torch.as_tensor(data['weights'],device=device,dtype=torch.float)
        if not bool((w>0).any()):return
        if kind=='ce': raw=F.cross_entropy(logits.reshape(-1,logits.shape[-1]),y.reshape(-1),reduction='none').reshape(y.shape)
        elif kind=='bce':raw=F.binary_cross_entropy_with_logits(logits,y,reduction='none')
        else:raw=F.smooth_l1_loss(logits,y,reduction='none')
        if raw.shape!=w.shape:raise ValueError('Label shape mismatch: '+name)
        terms[name]=weight*(raw*w).sum()/(w>0).sum();counts[name]=int((w>0).sum())
    for name in ('adequacy','actual_block','claims','modes','token_roles'):
        add(name,pred[name],name,weight=.5 if name=='token_roles' else 1.)
    add('source_relation',pred['source_relation'],'source_relation')
    for name in ('conflict','unsupported','errors','residual','whole','complete','continue_'):
        add(name,pred[name],name,'bce')
    for name in ('evidence','evidence_null'):add(name,pred[name],name,'bce',.5)
    add('edit_effect',pred['edit_effect'],'edit_effect','reg',1.)
    bs=[]
    for b in labels.get('bindings',[]):
        if b.get('weight',0)<=0:continue
        logits,sets=heads.binding.sets(pred['text'],b['reference'],b['providers'])
        target=b['target'];target=sorted(target) if isinstance(target,list) else target
        if target not in sets:raise ValueError('Binding target not represented; overflow must be masked')
        bs.append(F.cross_entropy(logits[None],torch.tensor([sets.index(target)],device=device))*b['weight'])
    if bs:terms['binding']=.5*torch.stack(bs).mean();counts['binding']=len(bs)
    if not terms:raise ValueError('No applicable semantic labels; refusing empty update')
    return sum(terms.values()),terms,counts

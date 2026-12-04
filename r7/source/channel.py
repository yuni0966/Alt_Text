"""Frozen learned measurement channel and law."""
import collections
import numpy as np
import torch
from torch import nn
import domain as D
FIELDS=(3,3,3,3,3,2)

def hot(i,n):return [float(i==j) for j in range(n)]

def ckkey(c):return D.digest({k:c[k] for k in ('n','sensor','roi','registered','interference')})

def kernel_feature(c,field,value):return np.array(hot(value,3)+hot(field,6)+hot(c['n']-3,4)+hot(D.SENSORS.index(c['sensor']),4)+[float(c['registered']),float(c['interference'])],dtype=np.float32)

class Channel(nn.Module):
 def __init__(self):super().__init__();self.net=nn.Sequential(nn.Linear(19,128),nn.GELU(),nn.Linear(128,128),nn.GELU(),nn.Linear(128,3))
 def forward(self,x):
  v=self.net(x);return v.masked_fill((x[...,3+5]>0)[...,None]&(torch.arange(3,device=v.device)==2),-torch.inf).log_softmax(-1)

class Law:
 def __init__(self,track,channel=None,priors=None):self.track=track;self.channel=channel;self.priors=priors or {};self.cache={};self.decoder_cache={};self.logical=collections.Counter()
 def pi(self,c):
  if self.track=='E':return D.prior_true(c)
  k=ckkey(c)
  if k not in self.priors:
   self.logical['unseen_prior_configuration_uniform_fallback']+=1;p=np.zeros(12);p[list(D.allowed(c))]=1/len(D.allowed(c));return p
  return np.array(self.priors[k])
 def lp_fields(self,c,w,k):
  nominal=D.nominal_render(c,w,k)
  if self.track=='E':
   actual=D.render(c,w,k);return [np.array([0. if i==val else -np.inf for i in range(n)]) for val,n in zip(actual,FIELDS)]
  ret=[]
  for f,v in enumerate(nominal):
   key=(c['n'],c['sensor'],c['registered'],c['interference'],f,v)
   if key not in self.cache:
    with torch.no_grad():p=self.channel(torch.tensor(kernel_feature(c,f,v),device='cuda')).double().cpu().numpy()[:FIELDS[f]]
    self.cache[key]=p;self.logical['kernel_compilation_NN_rows']+=1;self.logical['kernel_compilation_MAC']+=19*128+128*128+128*3
   ret.append(self.cache[key])
  return ret
 def decoder(self,c):
  if self.track=='E':return D.polarity(c)
  k=ckkey(c)
  if k not in self.decoder_cache:
   vals=[]
   for f in range(3):
    with torch.no_grad():p=self.channel(torch.tensor(kernel_feature(c,f,0),device='cuda')).cpu().numpy()
    vals.append(float(p[1]>p[0]))
   self.decoder_cache[k]=tuple(vals)
  return self.decoder_cache[k]
 def column(self,c,k,counter=None):
  out=[];gap=[]
  for w in c['words']:
   fs=self.lp_fields(c,w,k);obs=c['observation'];out.append(sum(v[o] for v,o in zip(fs,obs)));gap.append(sum(float(np.max(v)-v[o]) for v,o in zip(fs,obs)))
  if counter is not None:counter['program_calls']+=len(c['words']);counter['field_evaluations']+=6*len(c['words']);counter['candidate_checks']+=len(c['words'])
  return np.array(out),np.array(gap)
 def full(self,c):
  a=D.allowed(c);lp=np.full((len(c['words']),12),-np.inf);gap=np.full_like(lp,np.inf)
  for k in a:lp[:,k],gap[:,k]=self.column(c,k)
  return lp,gap
 def post(self,c,w):
  fs=[sum(v[o] for v,o in zip(self.lp_fields(c,w,k),c['observation'])) for k in D.allowed(c)];a=np.array(D.allowed(c));pi=self.pi(c);z=np.array(fs)+np.log(pi[a]);mx=z.max()
  if not np.isfinite(mx):return None
  v=np.zeros(12);v[a]=np.exp(z-mx);v/=v.sum();return v

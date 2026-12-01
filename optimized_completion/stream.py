import numpy as np
class Stream:
 def __init__(self,e):self.e=e;self.cache={}
 def get(self,c,i,start,n):
  key=(c,i);p=self.e['p'][c];q=self.e['b'][c] if i==0 else self.e['q'][c]
  if key not in self.cache:self.cache[key]=[np.random.default_rng([3317,self.e['seed'],c,i]),np.zeros((1,2),int)]
  rng,arr=self.cache[key]
  while len(arr)<=start+n:
   u=rng.random(4096);inc=np.stack([u<p,u<q],-1).cumsum(0)+arr[-1];arr=np.concatenate([arr,inc]);self.cache[key][1]=arr
  return arr[start+n]-arr[start]

"""Targeted regression checks for last-batch certification and expenditure."""
import numpy as np
import scalable_acquisition_v3 as v

class ZeroFailureProvider:
 def __init__(self):self.seconds=0.;self.records=[]
 def get(self,u,count,baseline=False):
  n=np.stack([count,np.zeros_like(count)],-1) if baseline else np.stack([np.zeros_like(count),count],-1)
  j=n//2;k=np.zeros_like(n)
  self.records.append(dict(baseline=baseline,u=u.tolist(),count=count.tolist(),n=n.tolist(),j=j.tolist(),k=k.tolist()))
  return n,j,k

def main():
 e=v.environment(2,'favorable');saved=v.MAX_ACQUISITION_BATCHES;v.MAX_ACQUISITION_BATCHES=1
 try:
  d=v.run(1,e,'probe_variance',1000000,provider=ZeroFailureProvider())
  assert d['success'] and d['reason']=='certified_repaid'
  assert len(d['records'])==2 and d['trace'][-1]['terminal_check']
  assert d['trace'][0]['riskmax']>.15 and d['trace'][-1]['riskmax']<=.15
  assert d['optional']>0 and d['controller_seconds']>=d['source_search_seconds']
  assert 1000000*d['trace'][-1]['gain_lower']>=d['optional']+d['controller_seconds']/v.UNIT
  # A zero-batch limit cannot falsely certify unobserved cheap actions.
  v.MAX_ACQUISITION_BATCHES=0
  f=v.run(2,e,'probe_variance',1000000,provider=ZeroFailureProvider())
  assert not f['success'] and f['reason']=='iteration_cap' and len(f['records'])==1
  # The same terminal helper must reject insufficient repayment and excessive risk.
  n=np.full((2,2),100000,int);k=np.zeros_like(n);j=n//2
  s=v.State(n,j,k,np.zeros((2,3)),np.ones((2,3)),np.array(0.),np.zeros(2,int),np.zeros(2,int));v.bounds(s)
  costs=np.array(e['costs']);w=np.array(e['weights'])
  assert v.terminal_gate(s,.2,costs,w,1000000,1,0)['success']
  assert not v.terminal_gate(s,.2,costs,w,1,1000,0)['success']
  s.up[:,1]=1
  assert not v.terminal_gate(s,.2,costs,w,1000000,0,0)['success']
  # Exact-target risk evidence is evaluated by the same protected direct path.
  s.fn[:]=100000;s.fk[:]=0
  assert v.terminal_gate(s,.2,costs,w,1000000,1,0,direct=True)['success']
 finally:v.MAX_ACQUISITION_BATCHES=saved
 print('PASS: last-batch success, zero-batch fallback, risk rejection, repayment rejection, direct-target evidence and cost charging')
if __name__=='__main__':main()

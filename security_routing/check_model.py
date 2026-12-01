"""Pre-freeze boundary and analytic-risk checks; no confirmation outcomes."""
import numpy as np
from network import environment,episodes,true_risk,Network,phase_environment
def main():
 comparisons=0;max_z=0.
 for law in ['benign','congested','unreachable']:
  e=environment(78131,law,0)
  for path in range(3):
   for c in range(2):
    j,k,d,g=episodes(e,1,c,path,'audit',200000)
    assert np.all(k<=j) and np.array_equal(k,d|g) and not np.any(d&g)
    q=true_risk(e,path)[c];z=abs(k.mean()-q)/np.sqrt(max(q*(1-q),1e-6)/len(k));max_z=max(max_z,z);assert z<6
    comparisons+=1
 e=environment(78133,'benign',0);net=Network(e)
 net.queue[:]=16;net.hard_down[:]=False
 for path in range(3):assert net.send(path,1)[0] is False
 net.queue[:]=0
 for path in range(3):assert net.send(path,1)[0] is True
 net.hard_down[:]=True
 for path in range(3):assert net.send(path,1)[1]=='unreachable'
 net.hard_down[:]=False;net.queue[:]=16;net.attack[:]=False
 net.tick(0,0,phase_environment(e,0));assert net.queue.max()>=12
 assert phase_environment(e,1)['outage'][0].min()==1
 assert phase_environment(e,2)['outage'][1].min()==1
 print({'status':'PASS','analytic_risk_comparisons':comparisons,'max_standardized_error':max_z,'checks':['K_subset_J','failure_cause_partition','saturated_queue','empty_queue','hard_outage','persistent_backlog','security_stage_switch']})
if __name__=='__main__':main()

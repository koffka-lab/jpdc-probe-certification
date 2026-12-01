"""Check production-observable applicability and replay every renewal decision."""
from pathlib import Path
import gzip,json
from study import environment
from operational_cache import fingerprint,compatible,renewal_decision
P=Path(__file__).resolve().parent
e=environment(999,0);cache=dict(fingerprint=fingerprint(e),expires_epoch=2)
assert compatible(cache,e,0)
assert not compatible(cache,e,2)
assert not compatible(cache,dict(e,config_id=1),0)
assert not compatible(cache,dict(e,C=9),0)
# Unannounced law drift is deliberately NOT detected by a configuration hash.
changed=dict(e,p=[.1]*8,b=[.2]*8,q=[.4]*8)
assert compatible(cache,changed,0)
assert renewal_decision(cache,e,0,0)['action']=='reuse'
cap=4096*8*sum(e['prior'])
assert renewal_decision(cache,e,2,cap-1)['action']=='defer'
assert renewal_decision(cache,e,2,cap)['action']=='renew'
n=0
for f in sorted((P/'records').glob('*.json.gz')):
    z=json.loads(gzip.decompress(f.read_bytes()));old=None
    for ep in z['epochs']:
        mode=0 if ep['mode']=='routine' else 1;e=ep['environment']
        rejected=mode==1 and not compatible(old,e,2)
        assert rejected==ep['stale_rejected']
        old=dict(fingerprint=fingerprint(e),expires_epoch=2 if mode==0 else 4)
        assert compatible(old,e,mode*2);n+=1
        actual=sum(x['primary_bytes']+x['backup_bytes'] for x in ep['baseline'])
        assert actual<=4096*8*sum(e['prior'])
assert n==80,n
result=dict(status='PASS',epochs_replayed=n,all_decisions_unchanged=True,unknown_law_drift_detected=False,
            renewal_payload_cap_bytes=cap,insufficient_renewal_allowance_defers=True,
            limitation='Configuration/expiry checks are bookkeeping and do not prove law compatibility')
(P/'cache_validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))

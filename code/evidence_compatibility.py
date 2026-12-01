"""Configuration and expiry guard. Eligibility is not a proof of law compatibility."""
from hashlib import sha256
import json
REQUIRED=('workload_law','workers','continuations','payload','timing_unit','transport','contention','affinity','model_protocol','implementation_hash')
def fingerprint(config):
 missing=set(REQUIRED)-set(config)
 if missing:raise ValueError('Missing configuration fields: '+','.join(sorted(missing)))
 return sha256(json.dumps({k:config[k] for k in REQUIRED},sort_keys=True,separators=(',',':')).encode()).hexdigest()
def reuse_check(record,configuration,rounds_used,requested_rounds):
 if min(rounds_used,requested_rounds)<0:raise ValueError('Round counts must be nonnegative')
 if record['configuration']!=fingerprint(configuration):return dict(eligible=False,reason='configuration_changed',remaining=0)
 remaining=max(0,int(record['usable_rounds'])-int(rounds_used))
 if requested_rounds>remaining:return dict(eligible=False,reason='evidence_lifetime_exceeded',remaining=remaining)
 return dict(eligible=True,reason='metadata_and_expiry_pass_only',remaining=remaining)

"""Observable-only production evidence applicability bookkeeping.

The acquisition experiment's reproducibility fingerprint includes its generating
parameters. This operational fingerprint deliberately excludes those unknown risks.
It detects declared configuration changes/expiry; it is not a drift detector.
"""
import hashlib,json
from transport import FRAME,RATES
def fingerprint(e):
    manifest=dict(config_id=e['config_id'],contexts=e['C'],frame_bytes=FRAME,
                  rates=RATES,redundant_copies=[7,1],receipt_rule='complete-frame-ACK',
                  transport='two-TCP-relays',protocol_version=1)
    return hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
def compatible(cache,e,epoch):return cache['fingerprint']==fingerprint(e) and epoch<cache['expires_epoch']

def renewal_decision(cache,e,epoch,payload_allowance):
    if compatible(cache,e,epoch):return dict(action='reuse',maximum_new_payload=0)
    worst=FRAME*8*sum(e['prior'])
    return dict(action='renew' if payload_allowance>=worst else 'defer',maximum_new_payload=worst)

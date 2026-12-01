from pathlib import Path
P=Path(__file__).resolve().parent
s=(P.parent/'mptcp_active_paths/guest_acquire.py').read_text()
s=s.replace('sockets=[];states=[];t=time.monotonic();before=counters(n)','sockets=[];states=[];mission=None;t=time.monotonic();before=counters(n)')
s=s.replace("if r['cmd']=='snapshot':", """if r['cmd']=='mission_start':
    from mission import Mission
    mission=Mission(r);print(json.dumps(dict(ok=True,**mission.status())),flush=True);continue
   if r['cmd']=='mission_status':
    print(json.dumps(dict(ok=True,**mission.status())),flush=True);continue
   if r['cmd']=='mission_policy':
    print(json.dumps(dict(ok=True,**mission.set_policy(r['epoch'],r['success']))),flush=True);continue
   if r['cmd']=='mission_finish':
    print(json.dumps(dict(ok=True,mission=mission.close())),flush=True);mission=None;continue
   if r['cmd']=='snapshot':""")
s=s.replace("for index in range(r['start'],r['start']+r['n']):", """for index in range(r['start'],r['start']+r['n']):
    if mission is not None and time.monotonic()-mission.origin>=r.get('epoch_end',float('inf')):break""")
s=s.replace("rows=rows,j=sum(x['j'] for x in rows)","rows=rows,requested_n=r['n'],window_expired=len(rows)<r['n'],j=sum(x['j'] for x in rows)")
s=s.replace("'server',str(C)]","'server',str(C+2)]")
s=s.replace("elif r['cmd'] in ['get','snapshot']:","elif r['cmd'] in ['get','snapshot','mission_start','mission_status','mission_policy','mission_finish']:")
(P/'guest_acquire.py').write_text(s)
b=(P.parent/'mptcp_active_paths/build.py').read_text().replace("shutil.copy2(P/'guest_acquire.py',G/'guest_acquire.py')","shutil.copy2(P/'guest_acquire.py',G/'guest_acquire.py')\nshutil.copy2(P/'mission.py',G/'mission.py')")
(P/'build.py').write_text(b)
print('Prepared persistent service transport extension')

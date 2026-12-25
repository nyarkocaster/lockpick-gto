import json,subprocess,shutil,numpy as np,time
CLI="/home/claude/np/cli/target/release/pontiac"
spot=json.load(open('/home/claude/nway/hv0.json')); res={}
for tag,its in (("a",300),("b",1200)):
    spot["target_exploitability_pct"]=0.01; spot["max_seconds"]=3000; spot["max_iterations"]=its; spot["threads"]=2; json.dump(spot,open(f'/tmp/nz{tag}.json','w')); shutil.rmtree(f'/tmp/nz{tag}_ex',ignore_errors=True); t0=time.time()
    subprocess.run([CLI,"solve",f"/tmp/nz{tag}.json","-o",f"/tmp/nz{tag}.out.json","--export-rivers",f"/tmp/nz{tag}_ex"],capture_output=True)
    sol=json.load(open(f'/tmp/nz{tag}.out.json')); print(tag,'solve',sol.get('exploitability_pct'),'%',round(time.time()-t0),'s',flush=True)
    idx=json.load(open(f'/tmp/nz{tag}_ex/index.json')); st=np.fromfile(f'/tmp/nz{tag}_ex/starts.bin','<f4').reshape(-1,6,1326)
    res[tag]={(r['path']):(r,st[r['n']].copy()) for r in idx['records']}
errs=[];reach=[]
for k,(r,a) in res['a'].items():
    if k not in res['b']: continue
    rb,b=res['b'][k]; ins=[p for p in range(3) if r['in_hand'][p]]
    if min(r['range_left'][p] for p in ins)<0.02 or min(rb['range_left'][p] for p in ins)<0.02: continue
    for p in ins:
        w=b[p]; m=(w>=0.02*w.max())&~np.isnan(a[3+p])&~np.isnan(b[3+p])
        if m.sum()<8: continue
        errs.append((np.abs(a[3+p]-b[3+p])[m]*w[m]).sum()/w[m].sum()/r['pot_bb']*100); reach.append(r['line_reach'])
errs=np.array(errs); reach=np.array(reach)
print('seat-starts compared:',len(errs)); print('a hand value differs between the two solves by, on average: %.2f%% of the pot at that start'%errs.mean())
for lo,hi in ((0,1e-4),(1e-4,1e-3),(1e-3,1e-2),(1e-2,1)):
    m=(reach>=lo)&(reach<hi); print('  line reach %g to %g: %d seat-starts, %.2f%%'%(lo,hi,m.sum(),errs[m].mean() if m.sum() else float('nan')))

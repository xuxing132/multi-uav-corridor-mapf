"""Measure CBS scaling by corridor width and number of agents."""
import csv,time
from pathlib import Path
from mapf_cbs import cbs
from mapf_baseline import prioritized,validate
from narrow_corridor_experiment import make_case,SIZE,HORIZON

rows=[]
for width in (1,2,3):
 for agents in (4,6,8):
  for case in range(10):
   seed=20261104+width*10000+agents*100+case
   blocked,starts,goals,_=make_case(seed,width,agents)
   for method in ('priority','CBS'):
    t=time.perf_counter()
    if method=='priority': paths=prioritized(starts,goals,SIZE,blocked,list(range(agents)),HORIZON); exp=0
    else:
     try: paths,exp=cbs(starts,goals,SIZE,blocked,HORIZON,5000,2.0)
     except TimeoutError: paths=None;exp=-1
    ms=(time.perf_counter()-t)*1000; ok=paths is not None and validate(paths,HORIZON)
    rows.append(dict(width=width,agents=agents,seed=seed,method=method,success=int(ok),
      soc=sum(len(p)-1 for p in paths) if ok else '',runtime_ms=round(ms,2),expansions=exp))
out=Path(__file__).resolve().parent/'cbs_corridor_scaling.csv'
with out.open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for width in (1,2,3):
 for agents in (4,6,8):
  g=[r for r in rows if r['width']==width and r['agents']==agents]
  print(width,agents,[(m,sum(r['success'] for r in g if r['method']==m),round(sum(r['runtime_ms'] for r in g if r['method']==m)/10)) for m in ('priority','CBS')])

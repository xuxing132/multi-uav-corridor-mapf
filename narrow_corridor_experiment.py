"""Minimal 8-agent, one-cell bidirectional corridor experiment."""
import csv, random, statistics, time
from pathlib import Path
from mapf_baseline import prioritized, validate

SIZE=32
HORIZON=SIZE*SIZE

def make_case(seed,width,agents):
    rng=random.Random(seed)
    wall_x=SIZE//2
    gap_y=SIZE//2
    blocked={(x,y) for x in range(SIZE) for y in range(SIZE)
             if x==wall_x and not (gap_y-width//2<=y<gap_y+(width+1)//2)}
    left=[(x,y) for x in range(2,wall_x-2) for y in range(gap_y-5,gap_y+6)]
    right=[(x,y) for x in range(wall_x+3,SIZE-2) for y in range(gap_y-5,gap_y+6)]
    per_side=agents//2
    starts_l=rng.sample(left,per_side); goals_r=rng.sample(right,per_side)
    starts_r=rng.sample(right,per_side); goals_l=rng.sample(left,per_side)
    return blocked, starts_l+starts_r, goals_r+goals_l, [0]*per_side+[1]*per_side

def solve(starts,goals,blocked,order):
    t=time.perf_counter(); paths=prioritized(starts,goals,SIZE,blocked,order,HORIZON)
    ms=(time.perf_counter()-t)*1000
    ok=paths is not None and validate(paths,HORIZON)
    return ok,(sum(len(p)-1 for p in paths) if ok else ''), (max(len(p)-1 for p in paths) if ok else ''),ms

def main():
    rows=[]
    for width in (1,2,3):
      for agents in (8,12):
       for case in range(20):
        seed=20261104+10000*width+100*agents+case
        blocked,starts,goals,direction=make_case(seed,width,agents)
        rng=random.Random(seed+100000)
        rand=[]
        for _ in range(10):
            o=list(range(agents)); rng.shuffle(o); rand.append(o)
        grouped=[]
        for k in range(10):
            first=k%2; a=[i for i in range(agents) if direction[i]==first]; b=[i for i in range(agents) if direction[i]!=first]
            rng.shuffle(a); rng.shuffle(b); grouped.append(a+b)
        for method,orders in [('random_10',rand),('direction_grouped_10',grouped)]:
            t=time.perf_counter(); results=[solve(starts,goals,blocked,o) for o in orders]
            runtime=(time.perf_counter()-t)*1000
            good=[x for x in results if x[0]]
            best=min(good,key=lambda x:x[1]) if good else None
            rows.append(dict(seed=seed,agents=agents,corridor_width=width,method=method,
                attempts=10,solved_attempts=len(good),success=int(best is not None),
                soc=best[1] if best else '',makespan=best[2] if best else '',runtime_ms=round(runtime,2)))
    out=Path(__file__).resolve().parent/'narrow_corridor_sweep.csv'
    with out.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    for width in (1,2,3):
      for agents in (8,12):
       for m in ('random_10','direction_grouped_10'):
        g=[r for r in rows if r['corridor_width']==width and r['agents']==agents and r['method']==m]; ok=[r for r in g if r['success']]
        print(width,agents,m,f"success {len(ok)}/20",'mean SOC',round(statistics.mean(r['soc'] for r in ok),2) if ok else 'NA',
              'mean ms',round(statistics.mean(r['runtime_ms'] for r in g),2))
    print('saved',out)
if __name__=='__main__': main()

"""Independent holdout: 20 new seeds per width, 8 agents, three baselines."""
import csv,random,time
from pathlib import Path
from mapf_baseline import prioritized,validate
from mapf_cbs import cbs
from narrow_corridor_experiment import make_case,SIZE,HORIZON

OUT=Path(__file__).resolve().parent/'final_holdout_corridor.csv'
FIELDS=['width','agents','seed','method','attempts','solved_attempts','status','success',
        'soc','makespan','runtime_ms','expansions']

def record(paths,horizon):
    if paths is None:return None
    if not validate(paths,horizon):raise AssertionError('Collision in returned solution')
    return sum(len(p)-1 for p in paths),max(len(p)-1 for p in paths)

def main():
    with OUT.open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=FIELDS);writer.writeheader()
        for width in (1,2,3):
            for trial in range(20):
                seed=20270000+width*1000+trial
                blocked,starts,goals,_=make_case(seed,width,8)
                methods=[('fixed',[list(range(8))])]
                rng=random.Random(seed+913)
                orders=[]
                for _ in range(10):
                    order=list(range(8));rng.shuffle(order);orders.append(order)
                methods.append(('random_restart_10',orders))
                for method,candidates in methods:
                    began=time.perf_counter(); solutions=[]
                    for order in candidates:
                        result=record(prioritized(starts,goals,SIZE,blocked,order,HORIZON),HORIZON)
                        if result is not None:solutions.append(result)
                    elapsed=(time.perf_counter()-began)*1000
                    best=min(solutions) if solutions else None
                    writer.writerow(dict(width=width,agents=8,seed=seed,method=method,
                        attempts=len(candidates),solved_attempts=len(solutions),
                        status='solved' if best else 'no_solution_found',success=int(best is not None),
                        soc=best[0] if best else '',makespan=best[1] if best else '',
                        runtime_ms=round(elapsed,3),expansions=0))
                began=time.perf_counter();timed_out=False
                try: paths,expansions=cbs(starts,goals,SIZE,blocked,HORIZON,5000,2.0)
                except TimeoutError: paths,expansions,timed_out=None,-1,True
                elapsed=(time.perf_counter()-began)*1000
                result=record(paths,HORIZON)
                writer.writerow(dict(width=width,agents=8,seed=seed,method='CBS',attempts=1,
                    solved_attempts=int(result is not None),
                    status='time_limit' if timed_out else 'solved' if result else
                      'expansion_limit' if expansions>=5000 else 'no_solution_found',
                    success=int(result is not None),soc=result[0] if result else '',
                    makespan=result[1] if result else '',runtime_ms=round(elapsed,3),expansions=expansions))
                stream.flush()
            print(f'width {width}: 20 holdout instances complete',flush=True)
    print(OUT)

if __name__=='__main__':main()

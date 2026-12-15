"""Summarize all holdout cases and paired costs only where both solve."""
import csv,statistics as st
from collections import defaultdict
from pathlib import Path

rows=list(csv.DictReader((Path(__file__).resolve().parent/'final_holdout_corridor.csv').open(encoding='utf-8')))
for width in (1,2,3):
    sample=[r for r in rows if int(r['width'])==width]
    by_seed=defaultdict(dict)
    for r in sample:by_seed[r['seed']][r['method']]=r
    print('width',width)
    for method in ('fixed','random_restart_10','CBS'):
        group=[r for r in sample if r['method']==method]
        solved=[r for r in group if r['success']=='1']
        print(method,'success',len(solved),'/20','mean runtime ms',
              round(st.mean(float(r['runtime_ms']) for r in group),2),
              'mean solved SOC',round(st.mean(int(r['soc']) for r in solved),2) if solved else 'NA',
              'timeouts',sum(r['status']=='time_limit' for r in group))
    for method in ('fixed','random_restart_10'):
        both=[v for v in by_seed.values() if v[method]['success']=='1' and v['CBS']['success']=='1']
        diff=[int(v[method]['soc'])-int(v['CBS']['soc']) for v in both]
        print(method,'minus CBS, paired n',len(diff),'mean',round(st.mean(diff),2) if diff else 'NA')
    restart_gain=[int(v['fixed']['soc'])-int(v['random_restart_10']['soc']) for v in by_seed.values()]
    print('restart gain over fixed: mean',round(st.mean(restart_gain),2),
          'median',st.median(restart_gain),
          'wins/ties/losses',sum(x>0 for x in restart_gain),
          sum(x==0 for x in restart_gain),sum(x<0 for x in restart_gain))
    for method in ('fixed','random_restart_10','CBS'):
        group=[r for r in sample if r['method']==method]
        print(method,'median runtime ms',round(st.median(float(r['runtime_ms']) for r in group),2),
              'mean solved makespan',round(st.mean(int(r['makespan']) for r in group if r['success']=='1'),2)
              if any(r['success']=='1' for r in group) else 'NA')

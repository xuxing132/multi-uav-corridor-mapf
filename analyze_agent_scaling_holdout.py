"""Summarize independent 4/6-agent holdout and the existing 8-agent holdout."""
import csv
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
files = (HERE / 'agent_scaling_holdout.csv', HERE / 'final_holdout_corridor.csv')
rows = []
for path in files:
    with path.open(newline='', encoding='utf-8') as stream:
        rows.extend(csv.DictReader(stream))

print('agents width fixed_success CBS_success CBS_timeouts CBS_mean_ms CBS_median_ms')
for agents in (4, 6, 8):
    for width in (1, 2, 3):
        group = [r for r in rows if int(r['agents']) == agents
                 and int(r['width']) == width]
        fixed = [r for r in group if r['method'] == 'fixed']
        cbs = [r for r in group if r['method'] == 'CBS']
        assert len(fixed) == len(cbs) == 20
        print(agents, width, sum(r['success'] == '1' for r in fixed),
              sum(r['success'] == '1' for r in cbs),
              sum(r['status'] == 'time_limit' for r in cbs),
              round(st.mean(float(r['runtime_ms']) for r in cbs), 2),
              round(st.median(float(r['runtime_ms']) for r in cbs), 2))

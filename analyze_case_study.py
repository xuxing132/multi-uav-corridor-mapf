"""Export a concrete width-one crossing schedule from the fixed-priority planner."""
import csv
from pathlib import Path

from mapf_baseline import distance, prioritized, validate
from narrow_corridor_experiment import HORIZON, SIZE, make_case

HERE = Path(__file__).resolve().parent
SEED = 20271000
blocked, starts, goals, direction = make_case(SEED, 1, 8)
paths = prioritized(starts, goals, SIZE, blocked, list(range(8)), HORIZON)
assert paths is not None and validate(paths, HORIZON)

rows = []
for i, path in enumerate(paths):
    independent = distance(starts[i], goals[i], SIZE, blocked)
    cost = len(path) - 1
    gap_visits = [t for t, p in enumerate(path) if p[0] == 16]
    rows.append(dict(agent=i+1,
                     direction='left_to_right' if direction[i] == 0 else 'right_to_left',
                     start=f'{starts[i][0]}:{starts[i][1]}',
                     goal=f'{goals[i][0]}:{goals[i][1]}',
                     first_gap_t=gap_visits[0],
                     final_gap_t=gap_visits[-1],
                     gap_visits=len(gap_visits),
                     arrival_t=cost,
                     wait_steps=sum(a == b for a, b in zip(path, path[1:])),
                     independent_distance=independent,
                     excess_cost=cost-independent))

out = HERE / 'case_study_crossing.csv'
with out.open('w', newline='', encoding='utf-8') as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print(out)
print('SOC', sum(r['arrival_t'] for r in rows),
      'makespan', max(r['arrival_t'] for r in rows))
for row in sorted(rows, key=lambda r: r['final_gap_t']):
    print(row)

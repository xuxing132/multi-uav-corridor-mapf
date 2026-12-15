"""Compare 10 random priorities with 10 overlap-guided priorities.

Uses rows 9-16 in each official scenario file, disjoint from earlier rows 1-8.
The heuristic and all seed rules are fixed in this script before evaluation.
"""
from __future__ import annotations

import csv
import random
import statistics
import time
from pathlib import Path

from diagnose_maze import shortest_path
from run_movingai import load_map
from run_priority_restart import heldout_cases, solve


def guided_orders(starts, goals, size, blocked, seed):
    begin = time.perf_counter()
    agents = len(starts)
    paths = [shortest_path(s, g, size, blocked) for s, g in zip(starts, goals)]
    route_cells = [set(path) for path in paths]
    overlaps = [sum(len(route_cells[i] & route_cells[j])
                    for j in range(len(paths)) if j != i)
                for i in range(len(paths))]
    scale = max(1, max(overlaps))
    score = [value / scale for value in overlaps]
    rng = random.Random(seed)
    orders = [sorted(range(agents), key=lambda i: (-score[i], i)),
              sorted(range(agents), key=lambda i: (score[i], i))]
    for k in range(8):
        noise = [rng.random() for _ in range(agents)]
        sign = 1 if k % 2 == 0 else -1
        orders.append(sorted(range(agents), key=lambda i: (sign * score[i] + noise[i], i)))
    return orders, (time.perf_counter() - begin) * 1000


def random_orders(seed, agents=8):
    rng = random.Random(seed)
    orders = []
    for _ in range(10):
        order = list(range(agents))
        rng.shuffle(order)
        orders.append(order)
    return orders


def main():
    rows = []
    for map_index, map_id in enumerate(('maze-32-32-2', 'random-32-32-20',
                                         'room-32-32-4')):
        prefix = Path('work/movingai') / map_id
        map_name, size, blocked = load_map(Path(str(prefix) + '.map.zip'))
        cases = list(heldout_cases(Path(str(prefix) + '.map-scen-random.zip'),
                                   map_name, size, blocked))
        for case_index, (name, starts, goals) in enumerate(cases):
            seed = 20261104 + 1000 * map_index + case_index
            random_candidates = random_orders(seed)
            guided_candidates, overhead = guided_orders(starts, goals, size, blocked, seed)
            for method, orders, setup_ms in (
                ('random_10', random_candidates, 0),
                ('overlap_guided_10', guided_candidates, overhead),
            ):
                best, solved, planning_ms = solve(starts, goals, size, blocked, orders)
                rows.append(dict(map=map_id, scenario=name, source_rows='9-16',
                                 method=method, attempts=10, distinct_orders=len(set(map(tuple, orders))),
                                 solved_attempts=solved, success=int(best is not None),
                                 soc=best[0] if best else '',
                                 makespan=best[1] if best else '',
                                 setup_ms=round(setup_ms, 3),
                                 planning_ms=round(planning_ms, 3),
                                 runtime_ms=round(setup_ms + planning_ms, 3), seed=seed))
        print(f'{map_id}: completed {len(cases)} scenarios', flush=True)
    out = Path('work/priority_budget_comparison.csv')
    with out.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for map_id in ('maze-32-32-2', 'random-32-32-20', 'room-32-32-4'):
        for method in ('random_10', 'overlap_guided_10'):
            group = [r for r in rows if r['map'] == map_id and r['method'] == method]
            costs = [r['soc'] for r in group if r['success']]
            print(f'{map_id} {method}: {len(costs)}/{len(group)} solved, '
                  f'mean SOC {statistics.mean(costs) if costs else float("nan"):.2f}, '
                  f'mean runtime {statistics.mean(r["runtime_ms"] for r in group):.2f} ms')
    print(f'Saved {out}')


if __name__ == '__main__':
    main()

"""Evaluate priority random restarts on unused Moving AI scenario rows.

The first eight rows of each maze scenario file were used for exploratory
diagnostics. This script uses rows 9-16, avoiding reuse of those instances.
"""
from __future__ import annotations

import csv
import random
import statistics
import time
import zipfile
from pathlib import Path

from mapf_baseline import distance, prioritized, validate
from run_movingai import load_map


def heldout_cases(scen_zip: Path, map_name: str, size: int, blocked: set):
    with zipfile.ZipFile(scen_zip) as archive:
        for name in sorted(n for n in archive.namelist() if n.endswith('.scen')):
            lines = archive.read(name).decode('ascii').splitlines()
            rows = [line.split() for line in lines[9:17]]
            if len(rows) != 8:
                raise ValueError(f'Expected eight held-out rows in {name}')
            starts, goals = [], []
            for row in rows:
                if len(row) != 9 or Path(row[1]).name != map_name:
                    raise ValueError(f'Bad row in {name}')
                if (int(row[2]), int(row[3])) != (size, size):
                    raise ValueError(f'Dimension mismatch in {name}')
                start = (int(row[4]), int(row[5]))
                goal = (int(row[6]), int(row[7]))
                if start in blocked or goal in blocked:
                    raise ValueError(f'Blocked endpoint in {name}')
                starts.append(start)
                goals.append(goal)
            if len(set(starts)) != 8 or len(set(goals)) != 8:
                raise ValueError(f'Duplicate start/goal in {name}')
            yield Path(name).name, starts, goals


def solve(starts, goals, size, blocked, orders):
    began = time.perf_counter()
    best = None
    solved = 0
    for order in orders:
        paths = prioritized(starts, goals, size, blocked, order, size * size)
        if paths is None:
            continue
        if not validate(paths, size * size):
            raise AssertionError('Planner returned colliding paths')
        solved += 1
        soc = sum(len(path) - 1 for path in paths)
        makespan = max(len(path) - 1 for path in paths)
        if best is None or (soc, makespan) < best:
            best = (soc, makespan)
    return best, solved, (time.perf_counter() - began) * 1000


def main():
    prefix = Path('work/movingai/maze-32-32-2')
    map_name, size, blocked = load_map(Path(str(prefix) + '.map.zip'))
    cases = list(heldout_cases(Path(str(prefix) + '.map-scen-random.zip'),
                               map_name, size, blocked))
    rows = []
    for case_index, (name, starts, goals) in enumerate(cases):
        dists = [distance(s, g, size, blocked) for s, g in zip(starts, goals)]
        if any(d is None for d in dists):
            raise ValueError(f'Unreachable agent in {name}')
        rng = random.Random(20261104 + case_index)
        random_orders = []
        for _ in range(10):
            order = list(range(8))
            rng.shuffle(order)
            random_orders.append(order)
        methods = (
            ('fixed', [list(range(8))]),
            ('longest_first', [sorted(range(8), key=lambda i: -dists[i])]),
            ('random_restart_10', random_orders),
        )
        for method, orders in methods:
            best, solved, runtime = solve(starts, goals, size, blocked, orders)
            rows.append(dict(scenario=name, source_rows='9-16', agents=8,
                             method=method, attempts=len(orders), solved_attempts=solved,
                             success=int(best is not None), soc=best[0] if best else '',
                             makespan=best[1] if best else '', runtime_ms=round(runtime, 3),
                             seed=20261104 + case_index))
    out = Path('work/maze_heldout_priority_restart.csv')
    with out.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for method in ('fixed', 'longest_first', 'random_restart_10'):
        group = [row for row in rows if row['method'] == method]
        costs = [row['soc'] for row in group if row['success']]
        print(f'{method}: {len(costs)}/{len(group)} solved; '
              f'mean SOC {statistics.mean(costs):.2f}; '
              f'mean runtime {statistics.mean(row["runtime_ms"] for row in group):.2f} ms')
    print(f'Saved {out}')


if __name__ == '__main__':
    main()

"""Inspect independent shortest-route overlap on official maze scenarios."""
from __future__ import annotations

import collections
import csv
import statistics
from pathlib import Path

from mapf_baseline import neighbors
from run_movingai import load_map, load_scenarios


def shortest_path(start, goal, size, blocked):
    queue = collections.deque([start])
    parent = {start: None}
    while queue:
        p = queue.popleft()
        if p == goal:
            result = []
            while p is not None:
                result.append(p)
                p = parent[p]
            return result[::-1]
        for q in neighbors(p, size, blocked):
            if q not in parent:
                parent[q] = p
                queue.append(q)
    raise ValueError('Unreachable goal')


def conflict_count(paths):
    count = 0
    for t in range(max(map(len, paths))):
        now = [p[min(t, len(p)-1)] for p in paths]
        for i in range(len(paths)):
            for j in range(i+1, len(paths)):
                count += now[i] == now[j]
                if t:
                    prev_i = paths[i][min(t-1, len(paths[i])-1)]
                    prev_j = paths[j][min(t-1, len(paths[j])-1)]
                    count += prev_i == now[j] and prev_j == now[i]
    return count


def main():
    prefix = Path('work/movingai/maze-32-32-2')
    map_name, size, blocked = load_map(Path(str(prefix)+'.map.zip'))
    scenarios = list(load_scenarios(Path(str(prefix)+'.map-scen-random.zip'),
                                    map_name, size, blocked, 8))[:25]
    exp = collections.defaultdict(dict)
    with Path('work/movingai_maze-32-32-2_8agents_25x1_2sec.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            exp[row['scenario']][row['method']] = row
    rows = []
    for name, starts, goals in scenarios:
        paths = [shortest_path(s, g, size, blocked) for s, g in zip(starts, goals)]
        shared = sum(len(set(paths[i]) & set(paths[j]))
                     for i in range(len(paths)) for j in range(i+1, len(paths)))
        corridor_load = sum(sum(1 for _ in neighbors(p, size, blocked)) <= 2
                            for route in paths for p in route)
        fixed = exp[name]['fixed_priority']
        longest = exp[name]['longest_first']
        cbs = exp[name]['CBS']
        rows.append(dict(scenario=name, shortest_route_conflicts=conflict_count(paths),
                         shared_cells=shared, corridor_load=corridor_load,
                         fixed_soc=fixed['sum_of_costs'], longest_soc=longest['sum_of_costs'],
                         longest_minus_fixed=int(longest['sum_of_costs'])-int(fixed['sum_of_costs']),
                         cbs_status=cbs['status']))
    output = Path('work/maze_diagnostics.csv')
    with output.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for metric in ('shortest_route_conflicts', 'shared_cells', 'corridor_load'):
        bad = [r[metric] for r in rows if r['longest_minus_fixed'] > 0]
        same = [r[metric] for r in rows if r['longest_minus_fixed'] == 0]
        print(f'{metric}: worse-order mean {statistics.mean(bad):.1f}, '
              f'equal-order mean {statistics.mean(same):.1f}')
    print('largest SOC gaps:', [(r['scenario'],r['longest_minus_fixed'])
                               for r in sorted(rows, key=lambda r:-r['longest_minus_fixed'])[:5]])
    print(f'Saved {output}')


if __name__ == '__main__':
    main()

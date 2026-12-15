"""Compare CBS and prioritized planning on official Moving AI MAPF scenarios.

Inputs are the original .zip downloads from movingai.com, not generated maps.
Only square maps, four-neighbor moves and unit costs are supported here.
"""
from __future__ import annotations

import argparse
import csv
import time
import zipfile
from pathlib import Path
from mapf_cbs import cbs
from mapf_baseline import distance, prioritized, validate


def load_map(zip_path: Path):
    with zipfile.ZipFile(zip_path) as z:
        members = [n for n in z.namelist() if n.endswith('.map')]
        if len(members) != 1:
            raise ValueError('Expected one .map member')
        name = Path(members[0]).name
        lines = z.read(members[0]).decode('ascii').splitlines()
    if len(lines) < 4 or lines[0] != 'type octile' or lines[3] != 'map':
        raise ValueError('Unexpected Moving AI map header')
    height = int(lines[1].split()[1])
    width = int(lines[2].split()[1])
    if width != height:
        raise ValueError('Current planners require square maps')
    grid = lines[4:4+height]
    if len(grid) != height or any(len(row) != width for row in grid):
        raise ValueError('Map dimensions mismatch')
    if any(ch not in '.G@OT' for row in grid for ch in row):
        raise ValueError('Unsupported terrain in map')
    blocked = {(x, y) for y, row in enumerate(grid) for x, ch in enumerate(row)
               if ch not in '.G'}
    return name, width, blocked


def load_scenarios(zip_path: Path, map_name: str, size: int, blocked, agents: int):
    with zipfile.ZipFile(zip_path) as z:
        names = sorted(n for n in z.namelist() if n.endswith('.scen'))
        for name in names:
            lines = z.read(name).decode('ascii').splitlines()
            if not lines or not lines[0].startswith('version '):
                raise ValueError(f'Bad scenario header: {name}')
            starts, goals = [], []
            for line in lines[1:1+agents]:
                f = line.split()
                if len(f) != 9 or Path(f[1]).name != map_name:
                    raise ValueError(f'Bad scenario row: {name}')
                if (int(f[2]), int(f[3])) != (size, size):
                    raise ValueError(f'Dimensions mismatch: {name}')
                s, g = (int(f[4]), int(f[5])), (int(f[6]), int(f[7]))
                if any(not (0 <= q[0] < size and 0 <= q[1] < size) or q in blocked
                       for q in (s, g)):
                    raise ValueError(f'Blocked/out-of-bounds endpoint: {name}')
                starts.append(s)
                goals.append(g)
            if len(starts) != agents or len(set(starts)) != agents or len(set(goals)) != agents:
                raise ValueError(f'Invalid agent endpoints: {name}')
            yield Path(name).name, starts, goals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--map-zip', type=Path, required=True)
    ap.add_argument('--scen-zip', type=Path, required=True)
    ap.add_argument('--agents', type=int, default=4)
    ap.add_argument('--max-scenarios', type=int, default=25)
    ap.add_argument('--repeats', type=int, default=1)
    ap.add_argument('--max-expansions', type=int, default=10000)
    ap.add_argument('--cbs-time-limit', type=float, default=None,
                    help='Wall-clock seconds per CBS run; timeout is recorded separately')
    ap.add_argument('--output', type=Path, default=Path('work/movingai_results.csv'))
    args = ap.parse_args()
    map_name, size, blocked = load_map(args.map_zip)
    rows = []
    for scen_name, starts, goals in list(load_scenarios(args.scen_zip, map_name, size, blocked,
                                                      args.agents))[:args.max_scenarios]:
        dists = [distance(s, g, size, blocked) for s, g in zip(starts, goals)]
        if any(d is None for d in dists):
            raise ValueError(f'Individually unreachable goal: {scen_name}')
        horizon = size * size
        methods = [
            ('CBS', lambda: cbs(starts, goals, size, blocked, horizon,
                                args.max_expansions, args.cbs_time_limit)),
            ('fixed_priority', lambda: (prioritized(starts, goals, size, blocked,
                                                    list(range(args.agents)), horizon), 0)),
            ('longest_first', lambda: (prioritized(starts, goals, size, blocked,
                                                  sorted(range(args.agents), key=lambda i: -dists[i]), horizon), 0)),
        ]
        for method, run in methods:
            for repeat in range(args.repeats):
                t0 = time.perf_counter()
                timed_out = False
                try:
                    paths, expansions = run()
                except TimeoutError:
                    paths, expansions, timed_out = None, -1, True
                runtime = (time.perf_counter() - t0) * 1000
                ok = paths is not None and validate(paths, horizon)
                status = ('time_limit' if timed_out else 'solved' if ok else
                          'expansion_limit' if method == 'CBS' and expansions >= args.max_expansions
                          else 'no_solution_found')
                rows.append(dict(map=map_name, scenario=scen_name, agents=args.agents,
                                 method=method, repeat=repeat, status=status, success=int(ok),
                                 sum_of_costs=sum(len(p)-1 for p in paths) if ok else '',
                                 makespan=max(len(p)-1 for p in paths) if ok else '',
                                 runtime_ms=round(runtime, 3), expansions=expansions))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for method in ('CBS', 'fixed_priority', 'longest_first'):
        group = [r for r in rows if r['method'] == method]
        print(f'{method}: {sum(r["success"] for r in group)}/{len(group)} solved, '
              f'mean runtime {sum(r["runtime_ms"] for r in group)/len(group):.2f} ms')
    print(f'Saved {args.output}')


if __name__ == '__main__':
    main()

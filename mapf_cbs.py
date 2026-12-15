"""Small-instance optimal CBS reference for the fixed-altitude grid model.

Run: python work/mapf_cbs.py --trials 30 --size 8 --agents 4
This is a coursework reference implementation, not a flight controller.
"""
from __future__ import annotations

import argparse
import csv
import heapq
import itertools
import time
from pathlib import Path

from mapf_baseline import distance, instance, neighbors, prioritized, validate
import random


def low_level(start, goal, size, blocked, v_constraints, e_constraints, horizon, deadline=None):
    if (start, 0) in v_constraints:
        return None
    future_goal = max((t for p, t in v_constraints if p == goal), default=-1)
    queue = [(abs(start[0]-goal[0]) + abs(start[1]-goal[1]), 0, start)]
    parent = {(start, 0): None}
    pops = 0
    while queue:
        pops += 1
        if deadline is not None and pops % 256 == 0 and time.perf_counter() >= deadline:
            raise TimeoutError('CBS time limit reached in low-level search')
        _, t, p = heapq.heappop(queue)
        if p == goal and t > future_goal:
            route = []
            state = (p, t)
            while state is not None:
                route.append(state[0])
                state = parent[state]
            return route[::-1]
        if t >= horizon:
            continue
        for q in (*neighbors(p, size, blocked), p):
            nt = t + 1
            state = (q, nt)
            if state in v_constraints or (p, q, t) in e_constraints or state in parent:
                continue
            parent[state] = (p, t)
            h = abs(q[0]-goal[0]) + abs(q[1]-goal[1])
            heapq.heappush(queue, (nt+h, nt, q))
    return None


def first_conflict(paths):
    end = max(len(p) for p in paths)
    for t in range(end):
        at = [p[min(t, len(p)-1)] for p in paths]
        for i in range(len(paths)):
            for j in range(i+1, len(paths)):
                if at[i] == at[j]:
                    return (i, j, 'vertex', at[i], t)
                if t:
                    pi = paths[i][min(t-1, len(paths[i])-1)]
                    pj = paths[j][min(t-1, len(paths[j])-1)]
                    if pi == at[j] and pj == at[i]:
                        return (i, j, 'edge', (pi, at[i], pj, at[j]), t-1)
    return None


def cbs(starts, goals, size, blocked, horizon, max_expansions=10000, max_seconds=None):
    deadline = time.perf_counter() + max_seconds if max_seconds is not None else None
    n = len(starts)
    root_v = [frozenset() for _ in range(n)]
    root_e = [frozenset() for _ in range(n)]
    root_paths = [low_level(starts[i], goals[i], size, blocked, root_v[i], root_e[i], horizon, deadline)
                  for i in range(n)]
    if any(p is None for p in root_paths):
        return None, 0
    counter = itertools.count()
    queue = [(sum(len(p)-1 for p in root_paths), next(counter), root_v, root_e, root_paths)]
    seen = set()
    expanded = 0
    while queue and expanded < max_expansions:
        if deadline is not None and time.perf_counter() >= deadline:
            raise TimeoutError('CBS time limit reached in high-level search')
        _, _, vs, es, paths = heapq.heappop(queue)
        expanded += 1
        conflict = first_conflict(paths)
        if conflict is None:
            assert validate(paths, horizon)
            return paths, expanded
        i, j, kind, item, t = conflict
        for agent in (i, j):
            child_v, child_e = list(vs), list(es)
            if kind == 'vertex':
                child_v[agent] = child_v[agent] | {(item, t)}
            else:
                a_from, a_to, b_from, b_to = item
                edge = (a_from, a_to, t) if agent == i else (b_from, b_to, t)
                child_e[agent] = child_e[agent] | {edge}
            key = (tuple(child_v), tuple(child_e))
            if key in seen:
                continue
            seen.add(key)
            child_paths = list(paths)
            child_paths[agent] = low_level(starts[agent], goals[agent], size, blocked,
                                           child_v[agent], child_e[agent], horizon, deadline)
            if child_paths[agent] is None:
                continue
            cost = sum(len(p)-1 for p in child_paths)
            heapq.heappush(queue, (cost, next(counter), child_v, child_e, child_paths))
    return None, expanded


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--trials', type=int, default=30)
    parser.add_argument('--size', type=int, default=8)
    parser.add_argument('--agents', type=int, default=4)
    parser.add_argument('--density', type=float, default=0.12)
    parser.add_argument('--seed', type=int, default=2026)
    parser.add_argument('--max-expansions', type=int, default=10000)
    parser.add_argument('--output', type=Path, default=Path('work/cbs_comparison.csv'))
    args = parser.parse_args()
    rng = random.Random(args.seed)
    rows = []
    horizon = args.size * args.size
    for trial in range(args.trials):
        blocked, starts, goals, dists = instance(rng, args.size, args.agents, args.density)
        methods = [
            ('CBS', lambda: cbs(starts, goals, args.size, blocked, horizon, args.max_expansions)),
            ('fixed_priority', lambda: (prioritized(starts, goals, args.size, blocked,
                                                    list(range(args.agents)), horizon), 0)),
            ('longest_first', lambda: (prioritized(starts, goals, args.size, blocked,
                                                  sorted(range(args.agents), key=lambda i: -dists[i]), horizon), 0)),
        ]
        for name, run in methods:
            start = time.perf_counter()
            paths, expansions = run()
            runtime = (time.perf_counter()-start)*1000
            ok = paths is not None and validate(paths, horizon)
            rows.append(dict(trial=trial, method=name, success=int(ok),
                             sum_of_costs=sum(len(p)-1 for p in paths) if ok else '',
                             makespan=max(len(p)-1 for p in paths) if ok else '',
                             runtime_ms=round(runtime, 3), expansions=expansions,
                             seed=args.seed, size=args.size, agents=args.agents, density=args.density))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', newline='', encoding='utf-8') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for name in ('CBS', 'fixed_priority', 'longest_first'):
        group = [r for r in rows if r['method'] == name]
        solved = [r for r in group if r['success']]
        print(f'{name}: {len(solved)}/{len(group)} solved, mean runtime '
              f'{sum(r["runtime_ms"] for r in group)/len(group):.2f} ms, '
              f'mean solved SOC {sum(r["sum_of_costs"] for r in solved)/len(solved):.2f}'
              if solved else f'{name}: 0/{len(group)} solved')
    print(f'Saved {args.output}')


if __name__ == '__main__':
    main()

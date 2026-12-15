"""Small, dependency-free MAPF baseline for a fixed-altitude UAV abstraction.

Run: python work/mapf_baseline.py --trials 30 --seed 2026
The output is a feasibility check, not a publishable UAV-flight result.
"""
from __future__ import annotations

import argparse
import csv
import heapq
import random
import time
from collections import deque
from pathlib import Path

Point = tuple[int, int]


def neighbors(p: Point, size: int, blocked: set[Point]):
    x, y = p
    for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
        if 0 <= q[0] < size and 0 <= q[1] < size and q not in blocked:
            yield q


def distance(start: Point, goal: Point, size: int, blocked: set[Point]):
    queue = deque([(goal, 0)])
    seen = {goal}
    while queue:
        p, d = queue.popleft()
        if p == start:
            return d
        for q in neighbors(p, size, blocked):
            if q not in seen:
                seen.add(q)
                queue.append((q, d + 1))
    return None


def plan_one(start: Point, goal: Point, size: int, blocked: set[Point],
             vertices: set[tuple[Point, int]], edges: set[tuple[Point, Point, int]],
             horizon: int):
    # A* in space-time. A goal is accepted only if it remains unreserved.
    frontier = [(abs(start[0]-goal[0]) + abs(start[1]-goal[1]), 0, start)]
    parent: dict[tuple[Point, int], tuple[Point, int] | None] = {(start, 0): None}
    while frontier:
        _, t, p = heapq.heappop(frontier)
        if p == goal and all((goal, k) not in vertices for k in range(t, horizon + 1)):
            path = []
            node: tuple[Point, int] | None = (p, t)
            while node is not None:
                path.append(node[0])
                node = parent[node]
            return path[::-1]
        if t == horizon:
            continue
        for q in (*neighbors(p, size, blocked), p):
            nt = t + 1
            if (q, nt) in vertices or (q, p, t) in edges:
                continue
            state = (q, nt)
            if state not in parent:
                parent[state] = (p, t)
                h = abs(q[0]-goal[0]) + abs(q[1]-goal[1])
                heapq.heappush(frontier, (nt + h, nt, q))
    return None


def prioritized(starts: list[Point], goals: list[Point], size: int,
                blocked: set[Point], order: list[int], horizon: int):
    vertices: set[tuple[Point, int]] = set()
    edges: set[tuple[Point, Point, int]] = set()
    result: list[list[Point] | None] = [None] * len(starts)
    for i in order:
        path = plan_one(starts[i], goals[i], size, blocked, vertices, edges, horizon)
        if path is None:
            return None
        result[i] = path
        for t, p in enumerate(path):
            vertices.add((p, t))
            if t + 1 < len(path):
                edges.add((p, path[t + 1], t))
        for t in range(len(path), horizon + 1):
            vertices.add((path[-1], t))
    return result


def validate(paths: list[list[Point]], horizon: int):
    for t in range(horizon + 1):
        now = [p[min(t, len(p)-1)] for p in paths]
        if len(set(now)) != len(now):
            return False
        if t:
            prev = [p[min(t-1, len(p)-1)] for p in paths]
            for i in range(len(paths)):
                for j in range(i+1, len(paths)):
                    if prev[i] == now[j] and prev[j] == now[i]:
                        return False
    return True


def instance(rng: random.Random, size: int, agents: int, density: float):
    for _ in range(1000):
        blocked = {(x, y) for x in range(size) for y in range(size)
                   if rng.random() < density}
        free = [(x, y) for x in range(size) for y in range(size) if (x, y) not in blocked]
        if len(free) < 2 * agents:
            continue
        points = rng.sample(free, 2 * agents)
        starts, goals = points[:agents], points[agents:]
        dists = [distance(s, g, size, blocked) for s, g in zip(starts, goals)]
        if all(d is not None for d in dists):
            return blocked, starts, goals, dists
    raise RuntimeError("Could not generate a connected instance")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--size", type=int, default=12)
    ap.add_argument("--agents", type=int, default=5)
    ap.add_argument("--density", type=float, default=0.12)
    ap.add_argument("--output", type=Path, default=Path("work/baseline_results.csv"))
    args = ap.parse_args()
    rng = random.Random(args.seed)
    rows = []
    horizon = args.size * args.size
    for trial in range(args.trials):
        blocked, starts, goals, dists = instance(rng, args.size, args.agents, args.density)
        for method, order in (("index", list(range(args.agents))),
                              ("longest_first", sorted(range(args.agents), key=lambda i: -dists[i]))):
            t0 = time.perf_counter()
            paths = prioritized(starts, goals, args.size, blocked, order, horizon)
            elapsed = time.perf_counter() - t0
            success = paths is not None and validate(paths, horizon)
            rows.append({"trial": trial, "method": method, "success": int(success),
                         "sum_of_costs": sum(len(p)-1 for p in paths) if success else "",
                         "makespan": max(len(p)-1 for p in paths) if success else "",
                         "runtime_ms": round(elapsed * 1000, 3), "seed": args.seed,
                         "size": args.size, "agents": args.agents, "density": args.density})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for method in ("index", "longest_first"):
        group = [r for r in rows if r["method"] == method]
        print(f"{method}: {sum(r['success'] for r in group)}/{len(group)} successful; "
              f"mean runtime {sum(r['runtime_ms'] for r in group)/len(group):.2f} ms")
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()

"""Post-hoc nested restart budgets on the original 60 eight-agent instances."""
import csv
import random
import time
from pathlib import Path

from mapf_baseline import prioritized, validate
from narrow_corridor_experiment import HORIZON, SIZE, make_case

HERE = Path(__file__).resolve().parent
OUT = HERE / 'restart_budget_curve.csv'
FIELDS = ['width', 'agents', 'seed', 'restart_budget', 'solved_attempts',
          'success', 'best_soc', 'best_makespan', 'cumulative_ms']


def main():
    with OUT.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for width in (1, 2, 3):
            for trial in range(20):
                seed = 20270000 + width * 1000 + trial
                blocked, starts, goals, _ = make_case(seed, width, 8)
                rng = random.Random(seed + 913)
                best = None
                solved = 0
                began = time.perf_counter()
                for attempt in range(1, 11):
                    order = list(range(8))
                    rng.shuffle(order)
                    paths = prioritized(starts, goals, SIZE, blocked, order, HORIZON)
                    if paths is not None:
                        if not validate(paths, HORIZON):
                            raise AssertionError('Collision in returned route')
                        solved += 1
                        score = (sum(len(p)-1 for p in paths),
                                 max(len(p)-1 for p in paths))
                        best = min(best, score) if best is not None else score
                    if attempt in (1, 2, 5, 10):
                        writer.writerow(dict(width=width, agents=8, seed=seed,
                            restart_budget=attempt, solved_attempts=solved,
                            success=int(best is not None),
                            best_soc=best[0] if best else '',
                            best_makespan=best[1] if best else '',
                            cumulative_ms=round((time.perf_counter()-began)*1000, 3)))
                stream.flush()
            print(f'width {width}: 20 nested-restart instances complete', flush=True)
    print(OUT)


if __name__ == '__main__':
    main()

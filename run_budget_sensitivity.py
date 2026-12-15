"""Post-hoc CBS time-budget sensitivity on 10 seeds per width from the holdout."""
import csv
import time
from pathlib import Path

from mapf_baseline import validate
from mapf_cbs import cbs
from narrow_corridor_experiment import HORIZON, SIZE, make_case

OUT = Path(__file__).resolve().parent / 'cbs_budget_sensitivity.csv'
FIELDS = ['width', 'agents', 'seed', 'budget_seconds', 'status', 'success',
          'soc', 'makespan', 'runtime_ms', 'expansions']


def main():
    with OUT.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for width in (1, 2, 3):
            for trial in range(10):
                seed = 20270000 + width * 1000 + trial
                blocked, starts, goals, _ = make_case(seed, width, 8)
                for budget in (0.25, 0.5, 1.0, 2.0):
                    began = time.perf_counter()
                    timed_out = False
                    try:
                        paths, expansions = cbs(starts, goals, SIZE, blocked,
                                                HORIZON, 5000, budget)
                    except TimeoutError:
                        paths, expansions, timed_out = None, -1, True
                    elapsed = (time.perf_counter() - began) * 1000
                    if paths is not None and not validate(paths, HORIZON):
                        raise AssertionError('Collision in returned CBS path')
                    solved = paths is not None
                    writer.writerow(dict(width=width, agents=8, seed=seed,
                        budget_seconds=budget,
                        status='time_limit' if timed_out else 'solved' if solved
                          else 'expansion_limit' if expansions >= 5000
                          else 'no_solution_found', success=int(solved),
                        soc=sum(len(path)-1 for path in paths) if solved else '',
                        makespan=max(len(path)-1 for path in paths) if solved else '',
                        runtime_ms=round(elapsed, 3), expansions=expansions))
                stream.flush()
            print(f'width {width}: 10 instances x 4 budgets complete', flush=True)
    print(OUT)


if __name__ == '__main__':
    main()

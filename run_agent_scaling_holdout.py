"""Independent 4/6-agent corridor holdout; complements the 8-agent main holdout."""
import csv
import time
from pathlib import Path

from mapf_baseline import prioritized, validate
from mapf_cbs import cbs
from narrow_corridor_experiment import HORIZON, SIZE, make_case

OUT = Path(__file__).resolve().parent / 'agent_scaling_holdout.csv'
FIELDS = ['width', 'agents', 'seed', 'method', 'status', 'success',
          'soc', 'makespan', 'runtime_ms', 'expansions']


def measure(paths):
    if paths is None:
        return None
    if not validate(paths, HORIZON):
        raise AssertionError('Collision in returned solution')
    return sum(len(path) - 1 for path in paths), max(len(path) - 1 for path in paths)


def main():
    with OUT.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for width in (1, 2, 3):
            for agents in (4, 6):
                for trial in range(20):
                    seed = 20280000 + 1000 * width + 100 * agents + trial
                    blocked, starts, goals, _ = make_case(seed, width, agents)
                    began = time.perf_counter()
                    paths = prioritized(starts, goals, SIZE, blocked,
                                        list(range(agents)), HORIZON)
                    runtime = (time.perf_counter() - began) * 1000
                    result = measure(paths)
                    writer.writerow(dict(width=width, agents=agents, seed=seed,
                        method='fixed', status='solved' if result else 'no_solution_found',
                        success=int(result is not None), soc=result[0] if result else '',
                        makespan=result[1] if result else '', runtime_ms=round(runtime, 3),
                        expansions=0))

                    began = time.perf_counter()
                    timed_out = False
                    try:
                        paths, expansions = cbs(starts, goals, SIZE, blocked,
                                                HORIZON, 5000, 2.0)
                    except TimeoutError:
                        paths, expansions, timed_out = None, -1, True
                    runtime = (time.perf_counter() - began) * 1000
                    result = measure(paths)
                    writer.writerow(dict(width=width, agents=agents, seed=seed,
                        method='CBS', status='time_limit' if timed_out else
                          'solved' if result else 'expansion_limit' if expansions >= 5000
                          else 'no_solution_found', success=int(result is not None),
                        soc=result[0] if result else '',
                        makespan=result[1] if result else '', runtime_ms=round(runtime, 3),
                        expansions=expansions))
                    stream.flush()
                print(f'width={width}, agents={agents}: 20 cases complete', flush=True)
    print(OUT)


if __name__ == '__main__':
    main()

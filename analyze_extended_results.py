"""Secondary descriptive statistics for the expanded course-paper appendix."""
import csv
import math
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def percentile(values, probability):
    values = sorted(values)
    location = (len(values) - 1) * probability
    lo = math.floor(location)
    hi = math.ceil(location)
    return values[lo] + (location - lo) * (values[hi] - values[lo])


def wilson(successes, total, z=1.959963984540054):
    p = successes / total
    d = 1 + z * z / total
    c = (p + z * z / (2 * total)) / d
    h = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / d
    return c - h, c + h


main = read('final_holdout_corridor.csv')
scaling = read('agent_scaling_holdout.csv')
public = read('work/priority_budget_comparison.csv')

print('MAIN: width method solved timeout mean_soc median_ms p90_ms median_exp')
for width in (1, 2, 3):
    for method in ('fixed', 'random_restart_10', 'CBS'):
        group = [r for r in main if int(r['width']) == width and r['method'] == method]
        assert len(group) == 20
        solved = [r for r in group if r['success'] == '1']
        times = [float(r['runtime_ms']) for r in group]
        expansions = [int(r['expansions']) for r in solved] if method == 'CBS' else []
        print(width, method, len(solved),
              sum(r['status'] == 'time_limit' for r in group),
              round(st.mean(int(r['soc']) for r in solved), 2) if solved else 'NA',
              round(st.median(times), 2), round(percentile(times, .9), 2),
              st.median(expansions) if expansions else 'NA')

print('CBS WILSON: agents width solved lower upper')
for agents in (4, 6, 8):
    source = scaling if agents < 8 else main
    for width in (1, 2, 3):
        group = [r for r in source if int(r['agents']) == agents
                 and int(r['width']) == width and r['method'] == 'CBS']
        count = sum(r['success'] == '1' for r in group)
        lower, upper = wilson(count, len(group))
        print(agents, width, count, round(lower, 3), round(upper, 3))

print('RESTART: width mean_gain median_gain wins ties losses mean_runtime_ratio')
for width in (1, 2, 3):
    cases = defaultdict(dict)
    for row in main:
        if int(row['width']) == width:
            cases[row['seed']][row['method']] = row
    differences = [int(v['fixed']['soc']) - int(v['random_restart_10']['soc'])
                   for v in cases.values()]
    ratios = [float(v['random_restart_10']['runtime_ms']) / float(v['fixed']['runtime_ms'])
              for v in cases.values()]
    print(width, round(st.mean(differences), 2), st.median(differences),
          sum(x > 0 for x in differences), sum(x == 0 for x in differences),
          sum(x < 0 for x in differences), round(st.mean(ratios), 2))

print('PUBLIC: map successes mean_SOC_random mean_SOC_guided W T L '
      'mean_ms_random mean_ms_guided')
public_gaps = []
for map_id in ('maze-32-32-2', 'random-32-32-20', 'room-32-32-4'):
    cases = defaultdict(dict)
    for row in public:
        if row['map'] == map_id:
            cases[row['scenario']][row['method']] = row
    assert len(cases) == 25
    random_rows = [v['random_10'] for v in cases.values()]
    guided_rows = [v['overlap_guided_10'] for v in cases.values()]
    gaps = [int(a['soc']) - int(b['soc']) for a, b in zip(random_rows, guided_rows)]
    public_gaps.extend(gaps)
    print(map_id, sum(r['success'] == '1' for r in random_rows),
          round(st.mean(int(r['soc']) for r in random_rows), 2),
          round(st.mean(int(r['soc']) for r in guided_rows), 2),
          sum(x > 0 for x in gaps), sum(x == 0 for x in gaps),
          sum(x < 0 for x in gaps),
          round(st.mean(float(r['runtime_ms']) for r in random_rows), 2),
          round(st.mean(float(r['runtime_ms']) for r in guided_rows), 2))
print('Public maps: guided wins/ties/losses', sum(x > 0 for x in public_gaps),
      sum(x == 0 for x in public_gaps), sum(x < 0 for x in public_gaps))

print('DIRECTION: agents width pairs mean_SOC_random mean_SOC_grouped grouped_minus_random W T L')
direction = read('narrow_corridor_sweep.csv')
for agents in (8, 12):
    for width in (1, 2, 3):
        cases = defaultdict(dict)
        for row in direction:
            if int(row['agents']) == agents and int(row['corridor_width']) == width:
                cases[row['seed']][row['method']] = row
        pairs = [(int(case['random_10']['soc']), int(case['direction_grouped_10']['soc']))
                 for case in cases.values() if all(r['success'] == '1' for r in case.values())]
        if len(pairs) != 20:
            raise ValueError('Expected 20 shared successes per directional comparison')
        print(agents, width, len(pairs), st.mean(a for a, b in pairs),
              st.mean(b for a, b in pairs), st.mean(b - a for a, b in pairs),
              sum(b < a for a, b in pairs), sum(b == a for a, b in pairs),
              sum(b > a for a, b in pairs))

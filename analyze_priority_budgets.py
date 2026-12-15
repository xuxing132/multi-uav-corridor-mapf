"""Summarize paired outcomes of the equal-attempt priority comparison."""
import csv
import statistics as stats
from pathlib import Path

rows = list(csv.DictReader(Path('work/priority_budget_comparison.csv').open(encoding='utf-8')))
for map_id in sorted({row['map'] for row in rows}):
    by_scenario = {}
    for row in rows:
        if row['map'] == map_id:
            by_scenario.setdefault(row['scenario'], {})[row['method']] = row
    pairs = [(int(case['random_10']['soc']), int(case['overlap_guided_10']['soc']))
             for case in by_scenario.values()]
    guided = [case['overlap_guided_10'] for case in by_scenario.values()]
    print(map_id, 'guided wins/ties/losses:',
          sum(g < r for r, g in pairs), sum(g == r for r, g in pairs),
          sum(g > r for r, g in pairs),
          'mean paired SOC gain:', round(stats.mean(r - g for r, g in pairs), 2),
          'mean distinct orders:', round(stats.mean(int(x['distinct_orders']) for x in guided), 2),
          'mean setup ms:', round(stats.mean(float(x['setup_ms']) for x in guided), 2))

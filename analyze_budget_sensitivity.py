"""Summarize the post-hoc CBS time-budget diagnostic."""
import csv
import statistics as st
from collections import defaultdict
from pathlib import Path

path = Path(__file__).resolve().parent / 'cbs_budget_sensitivity.csv'
with path.open(newline='', encoding='utf-8') as stream:
    rows = list(csv.DictReader(stream))

print('width budget_s solved timeouts mean_ms median_ms mean_solved_soc')
for width in (1, 2, 3):
    for budget in (0.25, 0.5, 1.0, 2.0):
        group = [r for r in rows if int(r['width']) == width
                 and float(r['budget_seconds']) == budget]
        assert len(group) == 10
        solved = [r for r in group if r['success'] == '1']
        print(width, budget, len(solved),
              sum(r['status'] == 'time_limit' for r in group),
              round(st.mean(float(r['runtime_ms']) for r in group), 2),
              round(st.median(float(r['runtime_ms']) for r in group), 2),
              round(st.mean(int(r['soc']) for r in solved), 2) if solved else 'NA')

print('Within-instance completion monotonicity violations:')
by_case = defaultdict(dict)
for row in rows:
    by_case[(row['width'], row['seed'])][float(row['budget_seconds'])] = row['success'] == '1'
violations = []
for key, outcomes in by_case.items():
    seen_success = False
    for budget in (0.25, 0.5, 1.0, 2.0):
        if seen_success and not outcomes[budget]:
            violations.append((key, budget))
        seen_success |= outcomes[budget]
print(violations)

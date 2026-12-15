"""Summarize nested restart budgets and check the ten-attempt SOC against the main CSV."""
import csv
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
with (HERE / 'restart_budget_curve.csv').open(newline='', encoding='utf-8') as stream:
    rows = list(csv.DictReader(stream))
with (HERE / 'final_holdout_corridor.csv').open(newline='', encoding='utf-8') as stream:
    original = list(csv.DictReader(stream))

reference = {(int(r['width']), r['seed']): int(r['soc']) for r in original
             if r['method'] == 'random_restart_10' and r['success'] == '1'}
ten = {(int(r['width']), r['seed']): int(r['best_soc']) for r in rows
       if int(r['restart_budget']) == 10 and r['success'] == '1'}
assert len(reference) == len(ten) == 60
assert reference == ten, 'Ten-attempt SOC differs from main holdout'
print('Ten-attempt SOC exactly matches all 60 archived main-holdout instances.')

print('width attempts solved mean_best_SOC median_best_SOC mean_cumulative_ms')
for width in (1, 2, 3):
    for attempts in (1, 2, 5, 10):
        group = [r for r in rows if int(r['width']) == width
                 and int(r['restart_budget']) == attempts]
        solved = [r for r in group if r['success'] == '1']
        assert len(group) == 20
        print(width, attempts, len(solved),
              round(st.mean(int(r['best_soc']) for r in solved), 2) if solved else 'NA',
              st.median(int(r['best_soc']) for r in solved) if solved else 'NA',
              round(st.mean(float(r['cumulative_ms']) for r in group), 2))

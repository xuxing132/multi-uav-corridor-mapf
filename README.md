# Bottleneck width and search budget in grid route coordination

This folder contains the code and original per-instance CSV files for a course paper prepared with the CVPR 2026 template. The model is synchronous four-neighbor MAPF on a fixed-altitude 2D grid. It is not a flight controller.

## Requirements

- Python 3.10 or newer
- Standard library only; no third-party Python packages
- Ordinary Windows, macOS, or Linux computer

## Reproduce the independent holdout

From this folder, run:

```sh
python run_final_holdout.py
python analyze_final_holdout.py
```

The first command regenerates `final_holdout_corridor.csv`. It uses widths 1, 2, 3; 8 agents; 20 fixed seeds per width; fixed prioritized planning, 10 seeded random restarts, and CBS with 5,000 high-level expansions and a 2-second wall-clock limit. The second command prints success, solved-only SOC, runtime, timeouts, and paired SOC on shared successes. All returned paths are checked for vertex and edge-swap collisions. Runtime varies by hardware and background load.

## Reproduce the agent-count extension

```sh
python run_agent_scaling_holdout.py
python analyze_agent_scaling_holdout.py
```

This independent-seed extension adds 20 instances for each of 4 and 6 agents at widths 1, 2, and 3 (120 new scenarios). It compares fixed prioritized planning with CBS using the same 5,000-expansion and 2-second limits. The analyzer combines these rows with the existing 8-agent holdout, without pooling different conditions. The extension was planned after inspecting the 8-agent results and is described as exploratory in the paper. Its original rows are in `agent_scaling_holdout.csv`.

## Reproduce post-hoc diagnostics

```sh
python run_budget_sensitivity.py
python analyze_budget_sensitivity.py
python run_restart_budget_curve.py
python analyze_restart_budget_curve.py
python analyze_case_study.py
python analyze_extended_results.py
```

The CBS budget diagnostic uses the first ten original 8-agent seeds per width at 0.25, 0.5, 1, and 2 seconds. The nested-restart diagnostic uses all sixty original 8-agent instances and records the best solution after 1, 2, 5, and 10 random orders. Its 10-attempt SOC is checked against the archived main CSV for every seed. The case-study script exports the schedule of seed 20271000. These are post-hoc analyses, not new independent holdouts. Their original outputs are `cbs_budget_sensitivity.csv`, `restart_budget_curve.csv`, and `case_study_crossing.csv`.

The four manuscript PNG figures can be regenerated with `python make_paper_figures.py`. This optional figure script requires Pillow; the planners and experiment analyzers above use only the Python standard library.

## Other experiments

```sh
python cbs_corridor_scaling.py
python narrow_corridor_experiment.py
```

These exploratory runs use seeds outside the main holdout. Some eight-agent development cases also appear in the directional comparison. The latter uses 20 seeds per width and team size (8 or 12), with ten orders per policy. Its 240 rows are in `narrow_corridor_sweep.csv`. Run `python analyze_extended_results.py` to check the six paired mean differences and the combined public-map counts.

## Public-map ordering comparison

From this folder, run `python compare_order_budgets.py` and then `python analyze_priority_budgets.py`. The six small ZIP files in `work/movingai/` are copies of the original Moving AI MAPF benchmark downloads. This exploratory comparison uses rows 9--16 from each random scenario file and writes `work/priority_budget_comparison.csv`. Its results do not establish a new ordering method.

## Definitions and limits

An agent may move to one cardinal neighbor or wait in each time step. Agents remain at their goals. SOC is the sum of path lengths, excluding the initial position; makespan is the maximum path length. CBS `time_limit` means it did not return a solution within two seconds; it does not establish that the instance is infeasible. The generator uses one vertical wall with a central opening, and all agents cross from one side to the other. Real UAV dimensions, continuous collisions, dynamics, communication, and disturbances are outside this model.

## Provenance

The accompanying LaTeX archive uses the CVPR 2026 author kit. The archived results were collected on November 4 and 5, 2026. Run analysis scripts first. To repeat the experiments, extract a second working copy so the timing records remain available.

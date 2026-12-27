# Submission report reproduction

This directory reproduces the simulation evidence and the 21-page research report. It uses the original implementation in the repository, including the D-014 gains (P = 0.50; PI = 0.25 / 0.06; hysteresis = 0.75 K). No plant, controller, observer, detector, sensor or metric implementation is replaced.

The report's historical evidence commit is [80ccd47832a9f608e6e0da2d7d643dc25c949554](https://github.com/EE-ECE-CONTROL-PROJ/ai-accelerator-thermal-control/tree/80ccd47832a9f608e6e0da2d7d643dc25c949554). This package was prepared on top of main f50042163c22426ccc29e6d077a34c2e70e73d68; the simulation modules and reference CSVs used here are unchanged between those two commits. Do not check out the historical commit expecting to find these new scripts.

## Run from the repository root

Python 3.11+ is recommended.

    python -m pip install -r report_reproduction/requirements.txt
    python -m report_reproduction.run_experiments
    python -m report_reproduction.long_protection
    python -m report_reproduction.build_report
    python -m report_reproduction.finalize

Or, after installing dependencies, execute everything with:

    python -m report_reproduction.finalize --rebuild

The first command installs the repository dependencies (including SciPy and Matplotlib) and the report-specific ReportLab and pypdf dependencies. On Windows, the renderer uses Arial/Cambria. On Linux, install DejaVu fonts (e.g., fonts-dejavu-core on Ubuntu); set REPORT_FONT_DIR to a directory with the DejaVu TTF fonts if needed. Font substitution can change typography and pagination margins. The builder checks all pages for overflow.

## What you get

| File | Purpose |
|---|---|
| run_experiments.py | Replays all 16 standard benchmark cases, 25 S4 noise runs, 120 retuned PI fault trials and supplementary experiments. Checks the results against the repository CSVs and archived reference evidence. |
| long_protection.py | Adds the two 2,000-second severe-cooling cases with and without the optional latched override (seed 400). |
| experiment_data.json | Compact committed reference: archived metrics and exact selected sample values from all 34 original traces. Missing numerical values are JSON null. This is not used as a substitute for fresh simulation output. |
| build_report.py | Renders the report from freshly produced full logs and repository tables as vector PDF. |
| report_pages.py | Page content, equations, tables, diagrams and plot definitions from the submission report. |
| finalize.py | Checks the report page count, figure captions and representative numerical values, verifies the complete logs against the reference and packages local reproducibility files. |

Full trajectories (approximately 28 MB before compression) are generated at results/experiment_data.json under this directory. The PDF and the reproducibility ZIP are also written under results/. Generated raw files are ignored in Git according to the team contribution rules. No result is inferred from the compact trace samples.

The public rebuild gives the six first names and withholds student IDs. For your private submission only, you may supply a local JSON object mapping those first names to their IDs using:

    python -m report_reproduction.build_report --roster path/to/private_roster.json

Never commit or share the private roster or an identifying PDF publicly. The recreated PDF uses the corrected proof-scope and AI-disclosure text from the revised submission. It is a reproducible rendering, not a byte-identical copy of the submitted PDF.

## Evidence map

| Report figure/table | Source |
|---|---|
| Figs. 1–3, Tables 1–3 | Architecture, params.py, analytic pole calculation, retune_noise.csv |
| Fig. 4 | S1 fixed clock and PI with/without conditional clamping |
| Fig. 5 | Observer starting at (30, 35) °C while plant starts at (55, 48) °C |
| Figs. 6–7, Table 5 | Benchmark and S4 applied clock / power traces |
| Fig. 8, Table 6 | Die-only ablation: set only the heatsink gain to zero |
| Figs. 9–10, Table 7 | Committed noise sweep and seed-0 replay at sigma=0.3 K |
| Fig. 11, Tables 8–9 | Seed-400 rolling residual and threshold, 120 PI trials and Role 6 reliability table |
| Fig. 12, Table 10 | Extended severe-cooling simulation (2,000 s, fault at 600 s) |

For the full team's benchmark, noise and reliability sweeps run python run_all.py --check. Role 4's validate_pi.py historically pins PI 0.50 / 0.12; the report uses Role 6's D-014 reliability runner with 0.25 / 0.06. The old validation remains intentionally unchanged. The unmerged sensor timing and alternative detector experiments are outside the submitted report's simulation scope.

AI assistance: recovering and organizing the report scripts, adapting them to the original repository imports, reproducing the verification and adding tests/documentation.


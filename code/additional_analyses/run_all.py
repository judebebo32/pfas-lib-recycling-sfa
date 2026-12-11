"""Run the three additional analyses and draw Figures 5, 9 and 10 (about one minute).
Run from the repository root:  python code/additional_analyses/run_all.py
"""
import os, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
for script in ['treatment_placement.py', 'compound_resolution.py', 'stage_balance.py', 'figures_5_9_10.py']:
    print(f'\n===== {script} =====')
    runpy.run_path(os.path.join(HERE, script), run_name='__main__')

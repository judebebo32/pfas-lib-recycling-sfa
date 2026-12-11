"""Load the study model from the repository notebook so the additional analyses reuse it unchanged.

The notebook's model cells (setup, formula evaluation, uncertain inputs and the Monte Carlo/Sobol/OAT run)
are executed once against data/model/PFAS_LIB_SFA_model_v4.xlsx. The published Monte Carlo draws
(seed and sample size from the `UA settings` worksheet) are therefore reused exactly.
"""
import json, os, pickle

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
NOTEBOOK = os.path.join(ROOT, 'notebooks', 'PFAS_SFA_reproduce.ipynb')
WORKBOOK = os.path.join(ROOT, 'data', 'model', 'PFAS_LIB_SFA_model_v4.xlsx')
OUT = os.path.join(ROOT, 'outputs', 'additional_analyses')
MODEL_CELLS = [1, 3, 5, 7]   # setup, formula evaluation, uncertain inputs, uncertainty and sensitivity analysis


def load_model():
    """Return the notebook namespace (Model, UNC, to_values, BASE, U, Y, OB, comp, cls, wbv, cells, ...)."""
    os.makedirs(OUT, exist_ok=True)
    nb = json.load(open(NOTEBOOK, encoding='utf-8'))
    G = dict(WORKBOOK=WORKBOOK, OUT=os.path.join(ROOT, 'outputs'))
    import matplotlib
    matplotlib.use('Agg')
    for i in MODEL_CELLS:
        exec(compile(''.join(nb['cells'][i]['source']), f'notebook cell {i}', 'exec'), G)
    return G


def save(obj, name):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), 'wb') as f:
        pickle.dump(obj, f)


def load(name):
    p = os.path.join(OUT, name)
    if not os.path.exists(p):
        raise FileNotFoundError(f'{p} not found: run the script that writes it first (see run_all.py)')
    with open(p, 'rb') as f:
        return pickle.load(f)

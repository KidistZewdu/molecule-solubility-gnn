# Molecular Solubility Prediction Using Graph Neural Networks

This project uses machine learning and molecular graphs to estimate how
soluble a molecule is in water. An Android app lets users enter a molecular
structure and view a prediction from the trained model.

## How it works

A molecule is represented as a graph:

- **Nodes** represent atoms.
- **Edges** represent chemical bonds.
- A graph neural network learns from atom and bond features to predict
  the molecule's measured log solubility.

## Dataset

The project uses the **ESOL** dataset from the
[MoleculeNet collection](https://deepchem.readthedocs.io/en/latest/api_reference/moleculenet.html).
It contains 1,128 molecules.

Molecules were divided into training, validation, and test sets by molecular
scaffold:

- Training: 902 molecules
- Validation: 113 molecules
- Test: 113 molecules

## Model results

The final model is a three-layer Graph Isomorphism Network with Edge features
(GINE). Results on the held-out test set were:

- **RMSE:** 1.229
- **MAE:** 0.960
- **R²:** 0.680

Solubility predictions are expressed in **log10(mol/L)**. These results are
from one dataset split and do not guarantee the same performance on every
molecule.

## Android app

The Flutter app accepts a molecule in SMILES format and displays the model's
prediction. For example, `CCO` represents ethanol.

The current prototype uses a USB connection to a laptop running the Python
prediction server. The model runs on the laptop.

## Project files

The code and other files are inside the [`github-upload`](github-upload) folder:

- `data/` — ESOL dataset
- `models/` — saved trained models
- `molecule_app/` — Flutter Android app
- `prediction_server.py` — local prediction server
- `training_notebook.ipynb` — training and evaluation notebook
- `train_esol.py` — command-line training and evaluation, with separate output folders for new runs
- `results/` — experiment details and data split

See the README inside `github-upload` for setup instructions. The original
notebook contains machine-specific paths that need adjustment on another PC.

## Note

This is an educational project. Predictions are model estimates, not
laboratory measurements.

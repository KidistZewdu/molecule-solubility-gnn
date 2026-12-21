# Molecular Solubility Prediction Using GINE

[**Watch the demo (MP4)**](https://raw.githubusercontent.com/KidistZewdu/project-demos/main/videos/molecule-solubility-gnn.mp4) · [How it works](#how-it-works) · [Model evaluation](#data-and-evaluation) · [Android app](#offline-android-app)

[![Molecular graph of ethanol showing the carbon, oxygen and hydrogen atoms in CCO](docs/preview.png)](https://raw.githubusercontent.com/KidistZewdu/project-demos/main/videos/molecule-solubility-gnn.mp4)

I built an Android app that estimates how much of a molecule dissolves in water. It accepts a molecular structure in SMILES format (for example, `CCO` for ethanol) and predicts aqueous solubility in **log₁₀(mol/L)**.

## How it works

RDKit converts the structure into a graph. Atoms are nodes and chemical bonds are edges. A three-layer **Graph Isomorphism Network with Edge Features (GINE)** learns from the atoms and their bonds. It combines the resulting graph information with calculated molecular properties to make one prediction.

## Data and evaluation

I trained the offline model on **6,870 records** from two datasets, with 902 from [ESOL (MoleculeNet)](https://deepchem.readthedocs.io/en/latest/api_reference/moleculenet.html) and 5,968 from AqSolDB. I used 859 validation records to choose the checkpoint. The evaluation covers **3,545 distinct held-out molecules** across six test sets, with no connectivity shared with the training set.

On the external **Ulrich** test set of **733 molecules**, the GINE model reached **RMSE 1.045** and **MAE 0.764** log units, with **R² 0.711**. On the three sets with a matched Extra Trees comparison, Extra Trees had lower RMSE. See [Project status](PROJECT_STATUS.md#model-data-and-test-results) for all six scores and the baseline comparison.

## Offline Android app

The Flutter app bundles RDKit and the trained GINE model. After installing v1.8, I can run predictions in airplane mode with the USB cable unplugged.

1. Search **Browse molecules** or paste a SMILES string.
2. Tap **Predict solubility** to see the estimate. The app also shows a reported value and the error when a measurement is available in the library.
3. Use **Unseen** to browse held-out examples or **Model results** to review the test scores.

The model uses molecular structure as its input. Temperature and pH are future work. A small temperature study and its results are documented in [Project status](PROJECT_STATUS.md#temperature-and-ph).

## Repository contents

- [Original project files](github-upload) include the ESOL notebook, model files, experiment results and the earlier server-based Flutter prototype.
- [Project status](PROJECT_STATUS.md) describes the offline v1.8 build and the latest evaluation. The v1.8 APK is distributed separately from the original prototype files.

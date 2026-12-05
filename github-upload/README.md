# Molecular Solubility Prediction with Graph Neural Networks

A student machine-learning project that predicts molecular water solubility from molecular graphs and displays predictions in a Flutter Android app. Each atom is a node and each bond is an edge.

## Dataset and results

The ESOL dataset contains 1,128 molecules. We grouped molecular scaffolds into 902 training, 113 validation and 113 test molecules. The best GINE model achieved validation RMSE **0.981** and test RMSE **1.229**, MAE **0.960**, and R² **0.680** in log10(mol/L). These are results on one split; they do not establish performance on all molecules. The test set was used for final evaluation.

Dataset: [DeepChem MoleculeNet / ESOL documentation](https://deepchem.readthedocs.io/en/latest/api_reference/moleculenet.html). Source: Delaney, J. S. (2004), “ESOL: Estimating Aqueous Solubility Directly from Molecular Structure.”

## What is included

- `training_notebook.ipynb`: original experiment notebook, with outputs removed. It contains original machine-specific `E:\EGraph_ML_Project` paths and setup cells and needs adaptation to retrain elsewhere; cells that start servers or install packages should be reviewed before running.
- `data/esol.csv`: input dataset.
- `models/`: trained PyTorch model checkpoints.
- `prediction_server.py`: local Python inference server.
- `molecule_app/`: Flutter Android application.
- `results/experiment_results.json`: split indices, model versions and metrics.

## Run the local model server

Install Python 3.14 and the dependencies, preferably in a virtual environment on a drive with sufficient space:

```text
python -m pip install -r requirements.txt
python prediction_server.py --check
python prediction_server.py
```

The server listens on `127.0.0.1:51723`. `--check` should output an ethanol (`CCO`) prediction near 1.263. The API accepts `POST /predict` with a JSON body such as `{"smiles":"CCO"}`. Opening the endpoint in a browser sends GET and will not run a prediction. Only load model checkpoint files you trust.

## Run the Android app over USB

Install Flutter and the Android SDK, connect an authorized Android device with USB debugging, and keep the Python server running. On a computer where Android SDK platform tools are in PATH:

```text
adb reverse tcp:51723 tcp:51723
cd molecule_app
flutter pub get
flutter run
```

Otherwise use the full path to `adb`. Enter `CCO`, use port 51723 and select **Predict solubility**. The debug build permits local cleartext HTTP for this USB demo; it is not a production network configuration. The model runs on the laptop, so the phone needs the server and USB connection.

This is an educational estimate, not an experimental measurement or a clinical or safety assessment.

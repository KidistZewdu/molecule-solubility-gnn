# Solubility project status

Updated 10 December 2026

## Offline Android app

We built Molecule Solubility v1.8 to estimate how much a molecule dissolves in water. The installed app works offline with the USB cable unplugged. We can search the library or enter a SMILES string, compare a prediction with a reported measurement when available, and browse similar training molecules.

## Model, data and test results

We trained a three-layer GINE graph neural network that uses atoms, bonds and calculated molecular properties to predict log solubility in log₁₀(mol/L). Our two training datasets supplied 6,870 records, including 902 from ESOL and 5,968 from AqSolDB. We used 859 validation records to choose the model checkpoint. The six test sets contain 3,545 distinct held-out molecules by molecular connectivity.

| Test set | Molecules | GNN RMSE | GNN R² | Extra Trees RMSE |
| --- | ---: | ---: | ---: | ---: |
| ESOL | 113 | 0.952 | 0.808 | 0.871 |
| AqSolDB | 746 | 1.036 | 0.806 | 0.901 |
| BigSolDB 2.0 | 265 | 1.386 | 0.392 | 1.291 |
| OChemUnseen | 1,573 | 1.578 | 0.373 | — |
| Ulrich | 733 | 1.045 | 0.711 | — |
| SOMAS | 115 | 1.791 | 0.335 | — |

Solubility is a continuous value, so we use regression scores. RMSE is measured in log solubility units. Extra Trees achieved lower RMSE in all three matched comparisons. Dashes indicate panels without a matched baseline in the app report.

## Temperature and pH

We tested a simple temperature correction at 30°C, 35°C and 40°C on 40 held-out molecules. RMSE decreased from 1.323 to 1.268 log units on this cohort, about 4%. We plan to validate the correction on more measurements and collect solubility data with recorded pH. The current app uses molecular structure as its input.

## Group presentation

We prepared slides covering our model, datasets, test scores and offline demo, with likely teacher questions and answers.

## Earlier report from 7 December 2026

The Android demo uses the expanded GINE model to estimate water solubility from a SMILES string. On the current local setup, ethanol (`CCO`) returns approximately **1.053 log₁₀(mol/L)**. That value is one model prediction. The results below compare predictions with measured values across many molecules.

### Results

- The expanded ensemble was trained on **8,274 molecules**. On a separate 733-molecule Ulrich benchmark, it scored **0.754 R²** and **0.964 RMSE**. The Android GNN scored **0.711 R²** and **1.045 RMSE** on the same benchmark.

- The weekly blend scored **0.756 R²** and **0.959 RMSE** on the 733 molecules. The change in RMSE was within the uncertainty of the test. Among the 132 molecules with frameworks absent from training, its RMSE was **1.167**, compared with **1.160** for the expanded ensemble.

- The room-temperature ensemble added 521 measured records from 20–30 °C and used stricter screening of older records. On 115 held-out SOMAS molecules measured at 25 °C, its RMSE was **1.713**, compared with **1.731** for the expanded ensemble. On the 31 molecules with frameworks absent from both training pools, RMSE was **1.168**, compared with **1.115**. Some sources contributed measurements for distinct molecules to both pools. Individual pH values were unavailable.

- The final data comparison held the model and three molecular-framework validation folds fixed. Relative to the 8,274-molecule training pool, adding 521 measurements raised the mean of the three source-specific RMSE ratios by **0.7%**, filtering 1,221 older records raised it by **2.5%**, and applying both changes raised it by **3.8%**. The 115-molecule test was kept out of this comparison.

RMSE is reported in log₁₀(mol/L). The best general-purpose benchmark remains the expanded ensemble. The room-temperature ensemble reached **0.981 training R²** and **0.392 test R²** on the SOMAS panel. The **0.98 test R²** target remains unmet.

### Next step

Test whether structural similarity can help flag less reliable predictions. Calibrate on held-out molecular frameworks and check how well the signal transfers to a separate panel before adding it to the Android demo.

### Data references

- [AqSolDBc and OChemUnseen](https://doi.org/10.1038/s41597-024-03105-6)

- [Ulrich water-solubility benchmark source](https://doi.org/10.1186/s13321-025-01000-9)

- [SOMAS measurements](https://doi.org/10.1038/s41597-022-01814-4)

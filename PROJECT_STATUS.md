# Solubility project status — 7 December 2026

The Android demo uses the expanded GINE model to estimate water solubility from a SMILES string. On the current local setup, ethanol (`CCO`) returns approximately **1.053 log₁₀(mol/L)**. That value is one model prediction. The results below compare predictions with measured values across many molecules.

## Results

- The expanded ensemble was trained on **8,274 molecules**. On a separate 733-molecule Ulrich benchmark, it scored **0.754 R²** and **0.964 RMSE**. The Android GNN scored **0.711 R²** and **1.045 RMSE** on the same benchmark.
- The weekly blend scored **0.756 R²** and **0.959 RMSE** on the 733 molecules. The change in RMSE was within the uncertainty of the test. Among the 132 molecules with frameworks absent from training, its RMSE was **1.167**, compared with **1.160** for the expanded ensemble.
- The room-temperature ensemble added 521 measured records from 20–30 °C and used stricter screening of older records. On 115 held-out SOMAS molecules measured at 25 °C, its RMSE was **1.713**, compared with **1.731** for the expanded ensemble. On the 31 molecules with frameworks absent from both training pools, RMSE was **1.168**, compared with **1.115**. Some sources contributed measurements for distinct molecules to both pools. Individual pH values were unavailable.
- The final data comparison held the model and three molecular-framework validation folds fixed. Relative to the 8,274-molecule training pool, adding 521 measurements raised the mean of the three source-specific RMSE ratios by **0.7%**, filtering 1,221 older records raised it by **2.5%**, and applying both changes raised it by **3.8%**. The 115-molecule test was kept out of this comparison.

RMSE is reported in log₁₀(mol/L). The best general-purpose benchmark remains the expanded ensemble. The room-temperature ensemble reached **0.981 training R²** and **0.392 test R²** on the SOMAS panel. The **0.98 test R²** target remains unmet.

## Next step

Test whether structural similarity can help flag less reliable predictions. Calibrate on held-out molecular frameworks and check how well the signal transfers to a separate panel before adding it to the Android demo.

## Data references

- [AqSolDBc and OChemUnseen](https://doi.org/10.1038/s41597-024-03105-6)
- [Ulrich water-solubility benchmark source](https://doi.org/10.1186/s13321-025-01000-9)
- [SOMAS measurements](https://doi.org/10.1038/s41597-022-01814-4)

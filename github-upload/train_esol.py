"""Reproduce the original ESOL scaffold-split experiment without changing saved models."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import json

parser = argparse.ArgumentParser(description="Train and evaluate the ESOL molecular GNN")
parser.add_argument("--epochs", type=int, default=100, help="Maximum epochs for the improved GNN")
parser.add_argument("--baseline-epochs", type=int, default=60, help="Maximum epochs for the first GNN")
parser.add_argument("--output-dir", type=Path, default=None, help="New directory for experiment outputs")
args = parser.parse_args()
if args.epochs < 1 or args.baseline_epochs < 1:
    parser.error("Epoch counts must be positive")
project = Path(__file__).resolve().parent
run_dir = args.output_dir or project / "runs" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
run_dir.mkdir(parents=True, exist_ok=False)
print("Saving this run to:", run_dir, flush=True)


import csv
import torch
from rdkit import Chem
from torch_geometric.data import Data

dataset_path = project / "data" / "esol.csv"
target_column = "measured log solubility in mols per litre"

graphs = []
skipped = []

with open(dataset_path, "r", encoding="utf-8-sig", newline="") as file:
    rows = csv.DictReader(file)

    for row_number, row in enumerate(rows, start=2):
        smiles = row["smiles"]
        molecule = Chem.MolFromSmiles(smiles)

        if molecule is None or molecule.GetNumAtoms() == 0:
            skipped.append((row_number, "Could not read molecule"))
            continue

        try:
            target = float(row[target_column])
        except (ValueError, TypeError):
            skipped.append((row_number, "Invalid target"))
            continue

        # Features for each atom
        atom_features = []
        for atom in molecule.GetAtoms():
            atom_features.append([
                atom.GetAtomicNum(),
                atom.GetDegree(),
                atom.GetFormalCharge(),
                int(atom.GetIsAromatic()),
                atom.GetMass() / 100.0,
            ])

        # Store each bond in both directions
        edges = []
        bond_features = []

        for bond in molecule.GetBonds():
            start = bond.GetBeginAtomIdx()
            end = bond.GetEndAtomIdx()

            features = [
                bond.GetBondTypeAsDouble(),
                int(bond.GetIsAromatic()),
            ]

            edges.extend([[start, end], [end, start]])
            bond_features.extend([features, features])

        x = torch.tensor(atom_features, dtype=torch.float)

        if edges:
            edge_index = torch.tensor(edges, dtype=torch.long).t().contiguous()
            edge_attr = torch.tensor(bond_features, dtype=torch.float)
        else:
            edge_index = torch.empty((2, 0), dtype=torch.long)
            edge_attr = torch.empty((0, 2), dtype=torch.float)

        graph = Data(
            x=x,
            edge_index=edge_index,
            edge_attr=edge_attr,
            y=torch.tensor([target], dtype=torch.float),
            smiles=smiles,
        )

        graphs.append(graph)

print("Graphs created:", len(graphs))
print("Rows skipped:", len(skipped))

if skipped:
    print("First skipped rows:", skipped[:5])

if graphs:
    print("\nFirst graph:")
    print("Atoms:", graphs[0].num_nodes)
    print("Bonds:", graphs[0].num_edges // 2)
    print("Atom features per atom:", graphs[0].x.shape[1])
    print("Measured log solubility:", graphs[0].y.item())
    print("SMILES:", graphs[0].smiles)

from collections import defaultdict
from rdkit import Chem
from rdkit.Chem import rdmolops
import math

# Group molecules by their structural scaffold
scaffold_groups = defaultdict(list)

for index, graph in enumerate(graphs):
    mol = Chem.MolFromSmiles(graph.smiles)
    scaffold_mol = rdmolops.MurckoDecompose(mol)
    scaffold = Chem.MolToSmiles(scaffold_mol, isomericSmiles=False)
    scaffold_groups[scaffold].append(index)

# Sort the groups from largest to smallest
groups = sorted(
    scaffold_groups.items(),
    key=lambda item: (-len(item[1]), item[0])
)

train_indices = []
val_indices = []
test_indices = []

train_limit = int(0.8 * len(graphs))
val_limit = int(0.9 * len(graphs))

for scaffold, indices in groups:
    if len(train_indices) + len(indices) <= train_limit:
        train_indices.extend(indices)
    elif len(train_indices) + len(val_indices) + len(indices) <= val_limit:
        val_indices.extend(indices)
    else:
        test_indices.extend(indices)

train_graphs = [graphs[i] for i in train_indices]
val_graphs = [graphs[i] for i in val_indices]
test_graphs = [graphs[i] for i in test_indices]

print("Training molecules:", len(train_graphs))
print("Validation molecules:", len(val_graphs))
print("Test molecules:", len(test_graphs))

# Baseline: predict the training average for every molecule
train_mean = sum(g.y.item() for g in train_graphs) / len(train_graphs)

baseline_rmse = math.sqrt(
    sum((g.y.item() - train_mean) ** 2 for g in val_graphs)
    / len(val_graphs)
)

print("\nTraining-set average:", round(train_mean, 3))
print("Baseline validation RMSE:", round(baseline_rmse, 3))

import math
import torch
import torch.nn as nn
import torch.nn.functional as F

from pathlib import Path
from torch_geometric.loader import DataLoader
from torch_geometric.nn import GINEConv, global_mean_pool

# Make the experiment repeatable
torch.manual_seed(42)

# Prepare batches of graphs
train_loader = DataLoader(train_graphs, batch_size=32, shuffle=True)
val_loader = DataLoader(val_graphs, batch_size=64, shuffle=False)

# Use only training data to scale the target
train_targets = torch.tensor([g.y.item() for g in train_graphs])
target_mean = train_targets.mean().item()
target_std = train_targets.std(unbiased=False).item()

class SolubilityGNN(nn.Module):
    def __init__(self, hidden_size=64):
        super().__init__()

        self.atom_encoder = nn.Linear(5, hidden_size)

        self.conv1 = GINEConv(
            nn.Sequential(
                nn.Linear(hidden_size, hidden_size),
                nn.ReLU(),
                nn.Linear(hidden_size, hidden_size),
            ),
            edge_dim=2,
        )

        self.conv2 = GINEConv(
            nn.Sequential(
                nn.Linear(hidden_size, hidden_size),
                nn.ReLU(),
                nn.Linear(hidden_size, hidden_size),
            ),
            edge_dim=2,
        )

        self.output = nn.Sequential(
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, 1),
        )

    def forward(self, batch):
        x = self.atom_encoder(batch.x)
        x = F.relu(self.conv1(x, batch.edge_index, batch.edge_attr))
        x = F.relu(self.conv2(x, batch.edge_index, batch.edge_attr))
        x = global_mean_pool(x, batch.batch)
        return self.output(x).view(-1)

model = SolubilityGNN()
optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

model_folder = run_dir
model_folder.mkdir(parents=True, exist_ok=True)
model_path = model_folder / "solubility_gnn.pt"

best_val_rmse = float("inf")
best_epoch = 0
epochs_without_improvement = 0
patience = 12

print("Training started...", flush=True)

for epoch in range(1, args.baseline_epochs + 1):
    model.train()
    total_loss = 0.0

    for batch in train_loader:
        optimizer.zero_grad()

        prediction = model(batch)
        scaled_target = (batch.y.view(-1) - target_mean) / target_std
        loss = F.mse_loss(prediction, scaled_target)

        loss.backward()
        optimizer.step()

        total_loss += loss.item() * batch.num_graphs

    model.eval()
    squared_error = 0.0
    count = 0

    with torch.no_grad():
        for batch in val_loader:
            scaled_prediction = model(batch)
            prediction = scaled_prediction * target_std + target_mean
            actual = batch.y.view(-1)

            squared_error += ((prediction - actual) ** 2).sum().item()
            count += actual.numel()

    val_rmse = math.sqrt(squared_error / count)

    if val_rmse < best_val_rmse:
        best_val_rmse = val_rmse
        best_epoch = epoch
        epochs_without_improvement = 0

        torch.save(
            {
                "model_state": model.state_dict(),
                "target_mean": target_mean,
                "target_std": target_std,
                "best_epoch": best_epoch,
                "validation_rmse": best_val_rmse,
            },
            model_path,
        )
    else:
        epochs_without_improvement += 1

    if epoch == 1 or epoch % 5 == 0:
        print(
            f"Epoch {epoch:2d} | "
            f"Validation RMSE: {val_rmse:.3f} | "
            f"Best: {best_val_rmse:.3f}",
            flush=True,
        )

    if epochs_without_improvement >= patience:
        print("Stopped early because validation stopped improving.")
        break

print("\nTraining complete!")
print("Best epoch:", best_epoch)
print("Best validation RMSE:", round(best_val_rmse, 3))
print("Baseline validation RMSE:", round(baseline_rmse, 3))
print("Model saved at:", model_path)

import csv
import math
import torch

# These are molecular properties already provided in the dataset.
# We do not use the measured target or the existing ESOL prediction.
feature_columns = [
    "Minimum Degree",
    "Molecular Weight",
    "Number of H-Bond Donors",
    "Number of Rings",
    "Number of Rotatable Bonds",
    "Polar Surface Area",
]

with open(dataset_path, "r", encoding="utf-8-sig", newline="") as file:
    dataset_rows = list(csv.DictReader(file))

# Check that the dataset rows still match our graphs
assert len(dataset_rows) == len(graphs)
assert all(
    row["smiles"] == graph.smiles
    for row, graph in zip(dataset_rows, graphs)
), "The rows and graphs are not aligned."

features = torch.tensor(
    [
        [float(row[column]) for column in feature_columns]
        for row in dataset_rows
    ],
    dtype=torch.float64,
)

targets = torch.tensor(
    [float(row[target_column]) for row in dataset_rows],
    dtype=torch.float64,
)

x_train = features[train_indices]
x_val = features[val_indices]
y_train = targets[train_indices]
y_val = targets[val_indices]

# Scale features using training data only
feature_mean = x_train.mean(dim=0)
feature_std = x_train.std(dim=0, unbiased=False)
feature_std[feature_std == 0] = 1

x_train = (x_train - feature_mean) / feature_std
x_val = (x_val - feature_mean) / feature_std

# Add a constant column for the model's intercept
x_train = torch.cat(
    [torch.ones((len(x_train), 1), dtype=torch.float64), x_train],
    dim=1,
)
x_val = torch.cat(
    [torch.ones((len(x_val), 1), dtype=torch.float64), x_val],
    dim=1,
)

print("Traditional baseline validation results:")

best_ridge_rmse = float("inf")
best_strength = None

for strength in [0.01, 0.1, 1.0, 10.0, 100.0]:
    penalty = torch.eye(x_train.shape[1], dtype=torch.float64) * strength
    penalty[0, 0] = 0  # Do not penalize the intercept

    weights = torch.linalg.solve(
        x_train.T @ x_train + penalty,
        x_train.T @ y_train,
    )

    predictions = x_val @ weights
    rmse = torch.sqrt(torch.mean((predictions - y_val) ** 2)).item()

    print(f"Regularization {strength:6.2f}: RMSE = {rmse:.3f}")

    if rmse < best_ridge_rmse:
        best_ridge_rmse = rmse
        best_strength = strength

print("\nBest traditional baseline RMSE:", round(best_ridge_rmse, 3))
print("Best GNN validation RMSE:", round(best_val_rmse, 3))
print("Average baseline RMSE:", round(baseline_rmse, 3))

import math
import torch
import torch.nn as nn
import torch.nn.functional as F

from pathlib import Path
from torch_geometric.nn import (
    GINEConv,
    global_mean_pool,
    global_add_pool,
)

torch.manual_seed(42)

class ImprovedSolubilityGNN(nn.Module):
    def __init__(self, hidden_size=64):
        super().__init__()

        self.atom_encoder = nn.Linear(5, hidden_size)

        def make_conv():
            return GINEConv(
                nn.Sequential(
                    nn.Linear(hidden_size, hidden_size),
                    nn.ReLU(),
                    nn.Linear(hidden_size, hidden_size),
                ),
                edge_dim=2,
            )

        self.conv1 = make_conv()
        self.conv2 = make_conv()
        self.conv3 = make_conv()

        self.output = nn.Sequential(
            nn.Linear(hidden_size * 2, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_size, 1),
        )

    def forward(self, batch):
        # Scale the atom features to make training more stable
        scale = batch.x.new_tensor([10.0, 4.0, 1.0, 1.0, 1.0])
        x = self.atom_encoder(batch.x / scale)

        x = F.relu(self.conv1(x, batch.edge_index, batch.edge_attr))
        x = F.relu(self.conv2(x, batch.edge_index, batch.edge_attr))
        x = F.relu(self.conv3(x, batch.edge_index, batch.edge_attr))

        mean_features = global_mean_pool(x, batch.batch)
        sum_features = global_add_pool(x, batch.batch) / 10.0

        graph_features = torch.cat(
            [mean_features, sum_features],
            dim=1,
        )

        return self.output(graph_features).view(-1)


model_v2 = ImprovedSolubilityGNN()
optimizer_v2 = torch.optim.AdamW(
    model_v2.parameters(),
    lr=0.001,
    weight_decay=0.0001,
)

scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
    optimizer_v2,
    mode="min",
    factor=0.5,
    patience=6,
)

model_path_v2 = run_dir / "solubility_gnn_v2.pt"
model_path_v2.parent.mkdir(parents=True, exist_ok=True)

best_v2_rmse = float("inf")
best_v2_epoch = 0
epochs_without_improvement = 0
patience = 20

print("Training improved GNN...", flush=True)

for epoch in range(1, args.epochs + 1):
    model_v2.train()

    for batch in train_loader:
        optimizer_v2.zero_grad()

        prediction = model_v2(batch)
        scaled_target = (batch.y.view(-1) - target_mean) / target_std

        loss = F.mse_loss(prediction, scaled_target)
        loss.backward()
        optimizer_v2.step()

    model_v2.eval()
    squared_error = 0.0
    count = 0

    with torch.no_grad():
        for batch in val_loader:
            prediction = model_v2(batch) * target_std + target_mean
            actual = batch.y.view(-1)

            squared_error += ((prediction - actual) ** 2).sum().item()
            count += actual.numel()

    val_rmse = math.sqrt(squared_error / count)
    scheduler.step(val_rmse)

    if val_rmse < best_v2_rmse:
        best_v2_rmse = val_rmse
        best_v2_epoch = epoch
        epochs_without_improvement = 0

        torch.save(
            {
                "model_state": model_v2.state_dict(),
                "target_mean": target_mean,
                "target_std": target_std,
                "best_epoch": best_v2_epoch,
                "validation_rmse": best_v2_rmse,
            },
            model_path_v2,
        )
    else:
        epochs_without_improvement += 1

    if epoch == 1 or epoch % 5 == 0:
        print(
            f"Epoch {epoch:3d} | "
            f"Validation RMSE: {val_rmse:.3f} | "
            f"Best: {best_v2_rmse:.3f}",
            flush=True,
        )

    if epochs_without_improvement >= patience:
        print("Stopped early because validation stopped improving.")
        break

print("\nTraining complete!")
print("Best epoch:", best_v2_epoch)
print("Improved GNN validation RMSE:", round(best_v2_rmse, 3))
print("First GNN validation RMSE:", round(best_val_rmse, 3))
print("Traditional baseline validation RMSE:", round(best_ridge_rmse, 3))
print("Improved model saved at:", model_path_v2)

import math
import torch
from torch_geometric.loader import DataLoader

# Load the best saved checkpoint, not the last training epoch
checkpoint = torch.load(
    model_path_v2,
    map_location="cpu",
    weights_only=True,
)

best_model = ImprovedSolubilityGNN()
best_model.load_state_dict(checkpoint["model_state"])
best_model.eval()

saved_mean = checkpoint["target_mean"]
saved_std = checkpoint["target_std"]

test_loader = DataLoader(test_graphs, batch_size=64, shuffle=False)

all_predictions = []
all_actual = []

with torch.no_grad():
    for batch in test_loader:
        prediction = best_model(batch) * saved_std + saved_mean

        all_predictions.extend(prediction.tolist())
        all_actual.extend(batch.y.view(-1).tolist())

# Calculate test metrics
n = len(all_actual)

rmse = math.sqrt(
    sum((pred - actual) ** 2
        for pred, actual in zip(all_predictions, all_actual)) / n
)

mae = sum(
    abs(pred - actual)
    for pred, actual in zip(all_predictions, all_actual)
) / n

actual_mean = sum(all_actual) / n
total_variation = sum((actual - actual_mean) ** 2 for actual in all_actual)
residual_variation = sum(
    (pred - actual) ** 2
    for pred, actual in zip(all_predictions, all_actual)
)

r_squared = 1 - residual_variation / total_variation

print("Test molecules:", n)
print("Saved model epoch:", checkpoint["best_epoch"])
print("Validation RMSE:", round(checkpoint["validation_rmse"], 3))
print("Test RMSE:", round(rmse, 3))
print("Test MAE:", round(mae, 3))
print("Test R²:", round(r_squared, 3))


summary = {
    "dataset": "ESOL", "split_method": "Murcko scaffold groups",
    "training_size": len(train_indices), "validation_size": len(val_indices), "test_size": len(test_indices),
    "train_indices": train_indices, "validation_indices": val_indices, "test_indices": test_indices,
    "best_epoch": checkpoint["best_epoch"], "validation_rmse": checkpoint["validation_rmse"],
    "test_rmse": rmse, "test_mae": mae, "test_r_squared": r_squared,
    "baseline_validation_rmse": baseline_rmse, "ridge_validation_rmse": best_ridge_rmse,
    "seed": 42, "epochs_requested": args.epochs,
}
(run_dir / "metrics.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
print("Results saved to", run_dir / "metrics.json")

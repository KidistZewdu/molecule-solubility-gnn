
import sys
import json
from pathlib import Path

project = Path(__file__).resolve().parent
sys.path.insert(0, str(project / "packages"))

import torch
import torch.nn as nn
import torch.nn.functional as F

from rdkit import Chem
from torch_geometric.data import Data, Batch
from torch_geometric.nn import GINEConv, global_mean_pool, global_add_pool
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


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


checkpoint = torch.load(
    project / "models" / "solubility_gnn_v2.pt",
    map_location="cpu",
    weights_only=True,
)

best_model = ImprovedSolubilityGNN()
best_model.load_state_dict(checkpoint["model_state"])
best_model.eval()

saved_mean = checkpoint["target_mean"]
saved_std = checkpoint["target_std"]


def predict_solubility(smiles):
    # Read the molecular structure
    molecule = Chem.MolFromSmiles(smiles)

    if molecule is None or molecule.GetNumAtoms() == 0:
        return "Invalid molecular structure. Please check the SMILES."

    # Build atom features in the same way as during training
    atom_features = []

    for atom in molecule.GetAtoms():
        atom_features.append([
            atom.GetAtomicNum(),
            atom.GetDegree(),
            atom.GetFormalCharge(),
            int(atom.GetIsAromatic()),
            atom.GetMass() / 100.0,
        ])

    # Build bond features in both directions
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

    if edges:
        edge_index = torch.tensor(
            edges, dtype=torch.long
        ).t().contiguous()

        edge_attr = torch.tensor(
            bond_features, dtype=torch.float
        )
    else:
        edge_index = torch.empty((2, 0), dtype=torch.long)
        edge_attr = torch.empty((0, 2), dtype=torch.float)

    graph = Data(
        x=torch.tensor(atom_features, dtype=torch.float),
        edge_index=edge_index,
        edge_attr=edge_attr,
    )

    batch = Batch.from_data_list([graph])

    # Predict using the best checkpoint loaded in the previous cell
    best_model.eval()

    with torch.no_grad():
        scaled_prediction = best_model(batch).item()
        prediction = scaled_prediction * saved_std + saved_mean

    return prediction

class PredictionHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/predict":
            self.send_error(404, "Use /predict")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))

            if length <= 0 or length > 4096:
                raise ValueError("Request size is invalid.")

            data = json.loads(self.rfile.read(length))
            smiles = data.get("smiles", "")

            if not isinstance(smiles, str) or not smiles.strip():
                raise ValueError("Please provide a SMILES string.")

            result = predict_solubility(smiles.strip())

            if isinstance(result, str):
                raise ValueError(result)

            response = {
                "smiles": smiles,
                "predicted_log_solubility": round(result, 3),
                "unit": "log10(mol/L)",
            }

            body = json.dumps(response).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        except (ValueError, json.JSONDecodeError) as error:
            self.send_error(400, str(error))

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    if "--check" in sys.argv:
        print("Ethanol prediction:", round(predict_solubility("CCO"), 3))
    else:
        server = ThreadingHTTPServer(
            ("127.0.0.1", 51723),
            PredictionHandler,
        )
        print("Model API running at http://127.0.0.1:51723/predict", flush=True)
        print("Keep this window open. Press Ctrl+C to stop.", flush=True)

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")
        finally:
            server.server_close()

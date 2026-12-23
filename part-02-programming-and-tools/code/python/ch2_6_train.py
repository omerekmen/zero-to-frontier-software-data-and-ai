"""Chapter 2.6: a module, a training loop, and saving the result safely."""

import pickle
import re
import time

import numpy as np
import polars as pl
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

torch.manual_seed(0)

# 1. Features and target from the rides of chapter 2.4
rides = pl.read_parquet("data/rides.parquet").sample(60_000, seed=0)
cities = sorted(rides["city"].unique().to_list())
num = rides.select("distance_km", "duration_min").to_numpy()
train_num = num[:50_000]  # scale with statistics of the training rows only
mean, std = train_num.mean(0), train_num.std(0)
feats = np.column_stack(
    [
        (num - mean) / std,
        rides["city"].to_numpy()[:, None] == np.array(cities),  # one-hot city
        rides["payment"].to_numpy() == "card",
    ]
).astype(np.float32)
target = rides["fare_eur"].to_numpy().astype(np.float32)
X, y = torch.from_numpy(feats), torch.from_numpy(target).unsqueeze(1)
Xtr, ytr, Xva, yva = X[:50_000], y[:50_000], X[50_000:], y[50_000:]
print(
    f"1. features {tuple(X.shape)}: 2 numeric, {len(cities)} city flags, 1 payment flag"
)


# 2. The model: a module holds parameters and defines forward()
def make_model() -> nn.Sequential:
    return nn.Sequential(
        nn.Linear(8, 32), nn.ReLU(), nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 1)
    )


model = make_model()
n_params = sum(p.numel() for p in model.parameters())
print(f"2. {n_params:,} parameters in", [type(m).__name__ for m in model])

# 3. The training loop
loader = DataLoader(TensorDataset(Xtr, ytr), batch_size=256, shuffle=True)
opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
loss_fn = nn.MSELoss()


def rmse(Xs: torch.Tensor, ys: torch.Tensor) -> float:
    model.eval()
    with torch.no_grad():
        return float(loss_fn(model(Xs), ys).sqrt())


start = time.perf_counter()
for epoch in range(1, 21):
    model.train()
    for xb, yb in loader:
        opt.zero_grad()  # 1. clear old gradients
        loss = loss_fn(model(xb), yb)  # 2. forward pass and loss
        loss.backward()  # 3. gradients of the loss
        opt.step()  # 4. update the parameters
    if epoch in (1, 5, 10, 20):
        print(
            f"3. epoch {epoch:>2}: train RMSE {rmse(Xtr, ytr):.3f}, validation RMSE {rmse(Xva, yva):.3f} euros"
        )
print(f"   20 epochs took {time.perf_counter() - start:.1f} s")

# 4. The best possible linear model: one line per city (the true form of the fares)
design = np.column_stack([feats[:, 2:7], feats[:, 2:7] * num[:, :1]])
coef, *_ = np.linalg.lstsq(design[:50_000], target[:50_000], rcond=None)
lin_rmse = np.sqrt(np.mean((design[50_000:] @ coef - target[50_000:]) ** 2))
print(f"4. per-city linear model, validation RMSE {lin_rmse:.3f} euros")

# 5. Save the weights, load them into a fresh model, check the predictions match
torch.save(model.state_dict(), "models/fare_mlp.pt")
fresh = make_model()
fresh.load_state_dict(torch.load("models/fare_mlp.pt"))  # weights_only=True by default
fresh.eval()
with torch.no_grad():
    same = torch.equal(fresh(Xva), model(Xva))
print(f"5. reloaded model gives identical predictions: {same}")
torch.save(model, "models/fare_mlp_pickled.pt")  # the whole object, via pickle
try:
    torch.load("models/fare_mlp_pickled.pt")
except pickle.UnpicklingError as err:
    first = re.sub(r"\x1b\[[0-9;]*m", "", str(err)).splitlines()[0]  # drop colours
    print(f"   loading a pickled module: {type(err).__name__}: {first}")

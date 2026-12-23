"""Chapter 2.9: hand the fare model of chapter 2.6 to Rust.

Writes the same features chapter 2.6 trained on (data/fare_features.csv), and the trained
weights as safetensors and ONNX. Times PyTorch inference, and retrains the same network
with one and two threads, so the Rust frameworks have a baseline.
"""

import time

import numpy as np
import polars as pl
import torch
from safetensors.torch import save_file
from torch import nn

# 1. The features of chapter 2.6, in the same order, from the same sample.
rides = pl.read_parquet("data/rides.parquet").sample(60_000, seed=0)
cities = sorted(rides["city"].unique().to_list())
num = rides.select("distance_km", "duration_min").to_numpy()
mean, std = num[:50_000].mean(0), num[:50_000].std(0)
feats = np.column_stack(
    [
        (num - mean) / std,
        rides["city"].to_numpy()[:, None] == np.array(cities),
        rides["payment"].to_numpy() == "card",
    ]
).astype(np.float32)
target = rides["fare_eur"].to_numpy().astype(np.float32)
names = ["distance_z", "duration_z", *[f"city_{c}" for c in cities], "card"]
table = pl.DataFrame(feats, schema=names).with_columns(
    fare=target, train=np.arange(60_000) < 50_000
)
table.write_csv("data/fare_features.csv", float_precision=9)
print(f"1. wrote data/fare_features.csv: {table.shape}, columns {table.columns}")


# 2. The trained model of chapter 2.6, saved as safetensors and as ONNX.
def make_model() -> nn.Sequential:
    return nn.Sequential(
        nn.Linear(8, 32), nn.ReLU(), nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 1)
    )


model = make_model()
model.load_state_dict(torch.load("models/fare_mlp.pt"))
model.eval()
state = {k: v.contiguous() for k, v in model.state_dict().items()}
save_file(state, "models/fare_mlp.safetensors")
print(f"2. safetensors: {[(k, tuple(v.shape)) for k, v in state.items()]}")
X = torch.from_numpy(feats)
xva, yva = X[50_000:], torch.from_numpy(target[50_000:]).unsqueeze(1)
torch.onnx.export(
    model,
    (xva[:1],),
    "models/fare_mlp.onnx",
    input_names=["x"],
    output_names=["fare"],
    dynamic_shapes=({0: torch.export.Dim("batch")},),
    verbose=False,  # no progress messages
)
print("   ONNX: models/fare_mlp.onnx")
with torch.no_grad():
    pred = model(xva)
rmse = float(((pred - yva) ** 2).mean().sqrt())
print(f"3. validation RMSE {rmse:.4f}; first predictions {pred[:3, 0].tolist()}")

# 3. Inference speed: one ride at a time, and the 10,000 validation rides at once.
torch.set_num_threads(1)
with torch.no_grad():
    one = xva[:1]
    for _ in range(1000):
        model(one)
    t = time.perf_counter()
    for _ in range(20_000):
        model(one)
    single_us = (time.perf_counter() - t) / 20_000 * 1e6
    best = float("inf")
    for _ in range(20):
        t = time.perf_counter()
        model(xva)
        best = min(best, time.perf_counter() - t)
print(
    f"4. PyTorch, 1 thread: {single_us:.1f} us per single ride, {best * 1e3:.2f} ms for 10,000"
)


# 4. The starting weights of a fresh network with seed 0, for the Rust frameworks to share.
torch.manual_seed(0)
init = {k: v.contiguous() for k, v in make_model().state_dict().items()}
save_file(init, "models/fare_mlp_init.safetensors")


# 5. Train the same network from scratch, as chapter 2.6 did, on 1 and 2 threads.
def train(threads: int) -> tuple[float, float]:
    torch.set_num_threads(threads)
    torch.manual_seed(0)
    net = make_model()
    opt = torch.optim.AdamW(net.parameters(), lr=3e-3)
    xtr, ytr = X[:50_000], torch.from_numpy(target[:50_000]).unsqueeze(1)
    g = torch.Generator().manual_seed(0)
    start = time.perf_counter()
    for _ in range(20):
        for idx in torch.randperm(50_000, generator=g).split(256):
            opt.zero_grad()
            loss = nn.functional.mse_loss(net(xtr[idx]), ytr[idx])
            loss.backward()
            opt.step()
    secs = time.perf_counter() - start
    with torch.no_grad():
        val = float(nn.functional.mse_loss(net(xva), yva).sqrt())
    return secs, val


for threads in [1, 2]:
    secs, val = train(threads)
    print(
        f"5. PyTorch training, {threads} thread(s): 20 epochs in {secs:.2f} s, validation RMSE {val:.4f}"
    )

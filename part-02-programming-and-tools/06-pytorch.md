# 2.6 PyTorch

[Contents](../README.md) · [Part II](README.md) · [← 2.5 Visualization](05-visualization.md) · [2.7 Rust from zero →](07-rust-from-zero.md) · [Code](code/)

PyTorch is the library most deep learning is written in. This chapter teaches its core: tensors, automatic differentiation, modules and the training loop, data loading, and the compiler, on a CPU, with every number measured on the test machine. It is the bridge from NumPy (chapter [2.3](03-numpy-and-vectorization.md)) to the neural networks of Part XIII.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | Tensors, autograd, modules and the training loop | Create and reshape tensors, get gradients from autograd, and write, train, save and reload a small model |
| L3 | Data loading, threads and precision, reproducibility and the classic bugs | Feed data efficiently, choose threads and number formats, make runs repeatable, and recognize the five most common training bugs |
| L4 | Under the hood, torch.compile | Explain storage, strides and the autograd graph, write a custom autograd function, and decide from measurements when compiling pays off |

**Prerequisites.** Chapters [2.2](02-python-for-ml.md) and [2.3](03-numpy-and-vectorization.md) (Python and NumPy). The autograd layer relies on Part I 1.4 (derivatives) and 1.6 (automatic differentiation); the training loop uses gradient descent from Part I 1.9.

The environment: PyTorch 2.15.0, released on 28 October 2026, on the two-core test machine with no GPU. Everything here runs on a CPU; the device layer shows how the same code moves to a GPU.

## [L2] Tensors

A *tensor* is PyTorch's array: a block of numbers with a shape and a dtype, like a NumPy array. Two things set it apart. A tensor lives on a *device* (the CPU or a GPU), and it can record the operations applied to it so that gradients can be computed later (the next layer). Most NumPy habits carry over: indexing, slicing, broadcasting and views work the same way. The differences that bite are the defaults: PyTorch's default float is 32-bit, NumPy's is 64-bit.

```python
"""Chapter 2.6: tensors: creating them, their dtype and shape, and how they share memory with NumPy."""

import numpy as np
import torch

# 1. Creating tensors; note the default dtypes
a = torch.tensor([[1, 2], [3, 4]])
b = torch.zeros(2, 3)
g = torch.Generator().manual_seed(0)
c = torch.randn(2, 3, generator=g)
print(f"1. a {a.dtype} {tuple(a.shape)} | b {b.dtype} | c {c.dtype}")
print(
    f"   NumPy's default float is {np.zeros(1).dtype}; torch's is {torch.get_default_dtype()}"
)
print("   c =", c)

# 2. Shapes: views share storage; transposing makes a non-contiguous view
x = torch.arange(12)
v = x.view(3, 4)
v[0, 0] = 100
print(f"2. after v[0, 0] = 100, x[0] = {x[0].item()} (same storage)")
t = v.T
print(f"   v.T contiguous: {t.is_contiguous()} | strides {v.stride()} -> {t.stride()}")
try:
    t.view(12)
except RuntimeError as err:
    print("   t.view(12) fails:", str(err).split(".")[0])
print(f"   t.reshape(12) works, copying: {t.reshape(12).data_ptr() != x.data_ptr()}")

# 3. Broadcasting follows NumPy's rules
col = torch.arange(3).reshape(3, 1)
row = torch.arange(4)
print(f"3. (3, 1) + (4,) -> {tuple((col + row).shape)}")

# 4. NumPy interop: from_numpy shares memory, torch.tensor copies
arr = np.arange(4.0)
shared = torch.from_numpy(arr)
copied = torch.tensor(arr)
arr[0] = -1.0
print(
    f"4. after arr[0] = -1: shared[0] = {shared[0].item()}, copied[0] = {copied[0].item()}"
)
print(f"   dtype kept from NumPy: {shared.dtype}")

# 5. Every tensor lives on a device; write code that moves to whichever exists
device = (
    torch.accelerator.current_accelerator()
    if torch.accelerator.is_available()
    else torch.device("cpu")
)
y = torch.ones(3, device=device)
print(
    f"5. accelerator available: {torch.accelerator.is_available()} | y is on {y.device}"
)
```

Output:

```text
1. a torch.int64 (2, 2) | b torch.float32 | c torch.float32
   NumPy's default float is float64; torch's is torch.float32
   c = tensor([[ 1.5410, -0.2934, -2.1788],
        [ 0.5684, -1.0845, -1.3986]])
2. after v[0, 0] = 100, x[0] = 100 (same storage)
   v.T contiguous: False | strides (4, 1) -> (1, 4)
   t.view(12) fails: view size is not compatible with input tensor's size and stride (at least one dimension spans across two contiguous subspaces)
   t.reshape(12) works, copying: True
3. (3, 1) + (4,) -> (3, 4)
4. after arr[0] = -1: shared[0] = -1.0, copied[0] = 0.0
   dtype kept from NumPy: torch.float64
5. accelerator available: False | y is on cpu
```

**Reading it.** Integers become `int64` and floats `float32`. That is a deliberate choice: neural networks rarely need 64-bit precision, and 32-bit numbers take half the memory and run faster. Mixing a `float64` tensor from NumPy with `float32` model weights is a common source of dtype errors, and line 4 shows how one sneaks in: `torch.from_numpy` keeps NumPy's `float64`. The seeded generator makes `randn` give the same numbers on every run, which the reproducibility layer builds on.

Views behave as in NumPy (chapter [2.3](03-numpy-and-vectorization.md)). `view` reinterprets the same storage, so writing through `v` changed `x`. The transpose only swaps the strides, from (4, 1) to (1, 4), so it is not contiguous, and `view` refuses to flatten it because no single stride can walk it in order. `reshape` falls back to a copy. `torch.from_numpy` goes further than a view: the tensor and the NumPy array share one buffer, so changing the array changed the tensor, while `torch.tensor` made an independent copy. That makes conversion free, and it means that changing one silently changes the other.

The last line is the pattern for device-agnostic code. `torch.accelerator` reports whichever accelerator this PyTorch build can use, such as a CUDA, ROCm or Apple GPU. Create tensors and models on that device, or call `.to(device)`, and the same script runs on a laptop and on a GPU server. Tensors on different devices cannot be combined in one operation, so moving the model and each batch to the same device is part of every training loop.

## [L2] Autograd

Training a model means following the gradient of a loss with respect to every parameter (Part I 1.9). PyTorch computes these gradients automatically with reverse-mode automatic differentiation (Part I 1.6). Mark a tensor with `requires_grad=True`, and every operation on it is recorded in a graph. Calling `.backward()` on a scalar result walks that graph backwards with the chain rule and stores each gradient in the `.grad` attribute of the leaf tensors.

```python
"""Chapter 2.6: autograd: how PyTorch computes gradients, and the traps around it."""

import torch

# 1. One variable: y = x^3 + 2x, so dy/dx = 3x^2 + 2 = 14 at x = 2
x = torch.tensor(2.0, requires_grad=True)
y = x**3 + 2 * x
y.backward()
print(f"1. y = {y.item()}, dy/dx = {x.grad.item() if x.grad is not None else None}")

# 2. The graph autograd recorded, walked back from the output
node, names = y.grad_fn, []
while node is not None:
    names.append(type(node).__name__)
    node = node.next_functions[0][0] if node.next_functions else None
print("2. graph from y backwards:", " <- ".join(names))

# 3. Gradients accumulate: a second backward adds to .grad
x.grad = None
for _ in range(2):
    (x**3 + 2 * x).backward()
print(
    f"3. after two backward calls without zeroing: {x.grad.item() if x.grad is not None else None}"
)

# 4. A least-squares loss: autograd against the formula and finite differences
g = torch.Generator().manual_seed(0)
X = torch.randn(100, 3, generator=g, dtype=torch.float64)
noise = 0.1 * torch.randn(100, generator=g, dtype=torch.float64)
t = X @ torch.tensor([1.0, -2.0, 0.5], dtype=torch.float64) + noise


def mse(w: torch.Tensor) -> torch.Tensor:
    return ((X @ w - t) ** 2).mean()


w = torch.zeros(3, dtype=torch.float64, requires_grad=True)
mse(w).backward()
assert w.grad is not None
w0 = w.detach()
formula = 2 / len(t) * X.T @ (X @ w0 - t)
eps = 1e-6
finite = torch.stack(
    [
        (mse(w0 + eps * e) - mse(w0 - eps * e)) / (2 * eps)
        for e in torch.eye(3, dtype=torch.float64)
    ]
)
print("4. autograd:", w.grad.numpy().round(6))
gap_formula = (w.grad - formula).abs().max().item()
gap_finite = (w.grad - finite).abs().max().item()
print(f"   largest gap: formula {gap_formula:.1e}, finite differences {gap_finite:.1e}")

# 5. Turning tracking off: inference and frozen values
with torch.no_grad():
    z = X @ w
print(
    f"5. inside no_grad: requires_grad={z.requires_grad} | detach(): {w.detach().requires_grad}"
)

# 6. backward needs a scalar unless you say how to weight each output
vec = X[:2] @ w
try:
    vec.backward()
except RuntimeError as err:
    print("6.", str(err))
```

Output:

```text
1. y = 12.0, dy/dx = 14.0
2. graph from y backwards: AddBackward0 <- PowBackward0 <- AccumulateGrad
3. after two backward calls without zeroing: 28.0
4. autograd: [-2.517895  4.515204 -0.734826]
   largest gap: formula 1.1e-16, finite differences 5.1e-10
5. inside no_grad: requires_grad=False | detach(): False
6. grad can be implicitly created only for scalar outputs
```

**Reading it.** Autograd gave dy/dx = 14, the value of 3x² + 2 at x = 2. Walking the graph from `y` shows what was recorded: `AddBackward0` for the final sum, then `PowBackward0` for x³, ending at `AccumulateGrad`, the node that writes into `x.grad`. (The walk follows only the first input of each node; the `2 * x` branch hangs off the add node too.) The graph is built during the forward computation and freed after `backward`, so it can change from one call to the next. That freedom to use ordinary Python control flow is called *define-by-run*.

Line 3 is the first classic bug: gradients *accumulate*. A second `backward` without clearing added another 14, giving 28. Accumulation is useful, for example to sum gradients over several small batches before one update, but it is why every training loop calls `optimizer.zero_grad()` before each backward pass.

For the least-squares loss, autograd matches the hand-derived formula 2/n · Xᵀ(Xw − t) to 1.1 × 10⁻¹⁶, the rounding error of float64, and matches central finite differences to 5.1 × 10⁻¹⁰, the truncation and rounding error of differencing with a step of 10⁻⁶. Comparing against finite differences is how you test a gradient you wrote yourself; the under-the-hood layer does it with `torch.autograd.gradcheck`. `torch.no_grad()` turns recording off, which saves memory and time during evaluation and inference, and `detach()` gives a tensor that shares the data but is cut out of the graph. Finally, `backward` without arguments works only on a scalar: for a vector output you must say how to weight each element, which is almost always a sign that you meant to reduce it to a loss first.

## [L2] Modules and the training loop

PyTorch organizes models as *modules*: subclasses of `nn.Module` that own their parameters and define a `forward` method. Layers such as `nn.Linear` are modules, models are modules made of modules, and `nn.Sequential` chains modules in order. An *optimizer* updates the parameters from their gradients, and a *loss function* measures the error. Together they make the training loop, which every PyTorch project repeats in some form:

1. `optimizer.zero_grad()` clears the old gradients.
2. `loss = loss_fn(model(x), y)` runs the forward pass.
3. `loss.backward()` computes new gradients.
4. `optimizer.step()` updates the parameters.

The script trains a small network to predict ride fares from distance, duration, city and payment method. We know the answer it should find: chapter [2.4](04-tabular-data-tools.md) generated each fare as a city's base fare plus its rate per kilometre, plus noise with a standard deviation of 0.5 euros.

```python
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
```

Output:

```text
1. features (60000, 8): 2 numeric, 5 city flags, 1 payment flag
2. 1,377 parameters in ['Linear', 'ReLU', 'Linear', 'ReLU', 'Linear']
3. epoch  1: train RMSE 0.571, validation RMSE 0.575 euros
3. epoch  5: train RMSE 0.505, validation RMSE 0.511 euros
3. epoch 10: train RMSE 0.501, validation RMSE 0.508 euros
3. epoch 20: train RMSE 0.501, validation RMSE 0.507 euros
   20 epochs took 5.5 s
4. per-city linear model, validation RMSE 0.507 euros
5. reloaded model gives identical predictions: True
   loading a pickled module: UnpicklingError: Weights only load failed. This file can still be loaded, to do so you have two options, do those steps only if you trust the source of the checkpoint.
```

**Reading it.** The network has 1,377 parameters: 8 × 32 + 32 in the first layer, 32 × 32 + 32 in the second, and 32 + 1 in the last. After one epoch its validation error was 0.575 euros; after 20 it was 0.507, the same as the linear model with one line per city, which has exactly the form the fares were generated with. Both sit just above 0.5, the noise chapter [2.4](04-tabular-data-tools.md) added, so neither can do better; the remaining 0.007 comes from estimating the parameters from 50,000 rows and from the particular 10,000 rides in the validation set. The network was never told that fares are linear in distance within a city, and it learned that from the data. Twenty epochs took 5.4 to 5.6 seconds over four runs.

Three details of the loop matter. The feature scaling uses the mean and standard deviation of the training rows only, the leakage rule from chapter [2.4](04-tabular-data-tools.md). `model.train()` and `model.eval()` switch layers such as dropout and batch normalization between their training and evaluation behaviour; this model has neither, but the habit prevents a bug the reproducibility layer shows. And `rmse` runs under `torch.no_grad()`, because evaluation needs no graph.

Saving shows the safe way to store a model. A `state_dict` is a plain dictionary from parameter names to tensors. Saved and loaded into a freshly built model, it reproduced the predictions exactly. Saving the whole module instead stores it with Python's `pickle`, and unpickling can run arbitrary code, so a downloaded checkpoint could take over your machine. Since PyTorch 2.6, `torch.load` defaults to `weights_only=True`, which refuses anything but tensors and a few safe types, so the pickled module was rejected. Save `state_dict`s, keep the code that builds the model, and pass `weights_only=False` only for files you created yourself.

## [L3] Data: Dataset and DataLoader

The training loop asked a `DataLoader` for batches. The loader is a small pipeline. A `Dataset` knows how many items there are and how to produce item number i. A *sampler* decides the order of the indices. Optional worker processes call the dataset in parallel, and a *collate* function stacks the items of one batch into tensors.

![How a DataLoader turns a Dataset into batches. The DataLoader pipeline as configured in this chapter](images/06-1-how-a-dataloader-turns-a-dataset.png)

*The DataLoader pipeline as configured in this chapter*

The design matters most when producing an item is expensive, such as reading an image file, decoding it and augmenting it. The script builds a dataset that turns each ride into features on demand, then measures what the per-item design costs and what workers buy.

```python
"""Chapter 2.6: Dataset and DataLoader: batching, shuffling, seeding, and worker processes."""

import time

import numpy as np
import polars as pl
import torch
from threadpoolctl import threadpool_limits  # type: ignore[import-untyped]
from torch.utils.data import DataLoader, Dataset

rides = pl.read_parquet("data/rides.parquet").head(20_000)
CITIES = sorted(rides["city"].unique().to_list())


class RideDataset(Dataset):
    """One ride per item, turned into features when it is asked for."""

    def __init__(self, frame: pl.DataFrame, work: int = 0) -> None:
        self.km = frame["distance_km"].to_numpy()
        self.city = frame["city"].to_numpy()
        self.fare = frame["fare_eur"].to_numpy()
        # extra per-item computation, standing in for decoding or augmenting
        self.work = work

    def __len__(self) -> int:
        return len(self.fare)

    def __getitem__(self, i: int) -> tuple[torch.Tensor, torch.Tensor]:
        x = np.zeros(1 + len(CITIES), dtype=np.float32)
        x[0] = self.km[i]
        x[1 + CITIES.index(self.city[i])] = 1.0
        if self.work:
            np.linalg.svd(np.random.default_rng(i).normal(size=(self.work, self.work)))
        return torch.from_numpy(x), torch.tensor(self.fare[i], dtype=torch.float32)


def one_blas_thread(worker_id: int) -> None:
    """DataLoader gives each worker one PyTorch thread; do the same for NumPy's BLAS."""
    threadpool_limits(limits=1, user_api="blas")


def epoch_seconds(loader: DataLoader) -> float:
    t0 = time.perf_counter()
    for _ in loader:
        pass
    return time.perf_counter() - t0


if __name__ == "__main__":  # worker processes re-import this file, so guard the script
    ds = RideDataset(rides)
    x0, y0 = ds[0]
    print(
        f"1. {len(ds):,} items; item 0: x {tuple(x0.shape)} {x0.tolist()}, y {y0.item()}"
    )

    # 2. The loader groups items into batches; default collation stacks them
    loader = DataLoader(
        ds, batch_size=64, shuffle=True, generator=torch.Generator().manual_seed(0)
    )
    xb, yb = next(iter(loader))
    print(
        f"2. batch shapes: x {tuple(xb.shape)}, y {tuple(yb.shape)}, {len(loader)} batches per epoch"
    )

    # 3. The same seed gives the same order on every run; another seed, another order
    def first_fares(seed: int) -> list[float]:
        dl = DataLoader(
            ds,
            batch_size=4,
            shuffle=True,
            generator=torch.Generator().manual_seed(seed),
        )
        return [round(v, 2) for v in next(iter(dl))[1].tolist()]

    print(
        "3. seed 0:",
        first_fares(0),
        "| seed 0 again:",
        first_fares(0),
        "| seed 1:",
        first_fares(1),
    )

    # 4. Per-item Python calls cost time: compare with slicing whole batches (best of 3)
    per_item = min(epoch_seconds(loader) for _ in range(3))
    X = torch.stack([ds[i][0] for i in range(len(ds))])
    Y = torch.tensor(ds.fare, dtype=torch.float32)

    def sliced_epoch() -> float:
        t0 = time.perf_counter()
        perm = torch.randperm(len(ds))
        for k in range(0, len(ds), 64):
            idx = perm[k : k + 64]
            _ = X[idx], Y[idx]
        return time.perf_counter() - t0

    sliced = min(sliced_epoch() for _ in range(3))
    print(
        f"4. one epoch: per-item loader {per_item * 1000:.0f} ms, preloaded batch slicing {sliced * 1000:.1f} ms"
    )

    # 5. When each item costs real work, worker processes run __getitem__ in parallel
    heavy = RideDataset(rides.head(4_000), work=40)
    # Since Python 3.14, Linux starts workers from a forkserver process, which imports
    # this script once; the first loader with workers pays for that, so time it apart
    first = DataLoader(
        heavy, batch_size=64, num_workers=1, worker_init_fn=one_blas_thread
    )
    print(
        f"5. first epoch with a worker, forkserver start included: {epoch_seconds(first):.2f} s"
    )
    for workers in [0, 1, 2]:
        dl = DataLoader(
            heavy, batch_size=64, num_workers=workers, worker_init_fn=one_blas_thread
        )
        print(f"5. per-item work, num_workers={workers}: {epoch_seconds(dl):.2f} s")
```

Output:

```text
1. 20,000 items; item 0: x (6,) [1.1699999570846558, 0.0, 1.0, 0.0, 0.0, 0.0], y 4.139999866485596
2. batch shapes: x (64, 6), y (64,), 313 batches per epoch
3. seed 0: [6.37, 7.24, 6.92, 12.17] | seed 0 again: [6.37, 7.24, 6.92, 12.17] | seed 1: [4.44, 5.28, 7.14, 5.89]
4. one epoch: per-item loader 84 ms, preloaded batch slicing 1.9 ms
5. first epoch with a worker, forkserver start included: 2.25 s
5. per-item work, num_workers=0: 1.12 s
5. per-item work, num_workers=1: 1.29 s
5. per-item work, num_workers=2: 0.67 s
```

**Reading it.** Item 0 is a ride of 1.17 km in the second city, Madrid, with a fare of 4.14 euros. Both numbers print with a tail of digits (1.1699999570846558) because they are now float32, which cannot store 1.17 exactly; Part I 1.12 explains why. The loader stacked 64 items into tensors of shape (64, 6) and (64,), and 20,000 rides make 313 batches, the last one partial (`drop_last=True` would skip it). Passing a seeded `generator` makes the shuffled order identical on every run, which the next layer needs.

The per-item design has a price. One epoch through `__getitem__` took 76 to 87 ms over four runs, while slicing whole batches out of tensors already in memory took 1.7 to 1.9 ms, about 45 times less, because the loader makes 20,000 Python calls and stacks 313 batches, where slicing makes 313 indexing calls. For data that fits in memory, preload it as tensors and index whole batches directly. The training loop's `TensorDataset` held preloaded tensors, but its loader still fetched them one item at a time; slicing as above removes that overhead.

When each item really costs work (here a small SVD standing in for image decoding), worker processes help, once two details are handled. First, `DataLoader` gives each worker one PyTorch thread but leaves NumPy's BLAS library at one thread per core, so two workers on two cores ran four BLAS threads that fought over the cores: without `worker_init_fn=one_blas_thread`, an epoch with two workers took 3.6 to 28 seconds over four runs. Second, since Python 3.14 Linux starts workers from a *forkserver* process instead of copying the main one with fork. The forkserver imports the script once, so the first loader with workers took 1.9 to 2.5 seconds, and the script's top-level code sits under `if __name__ == "__main__":` so that the import does not rerun it. After that, one epoch took 0.97 to 1.14 seconds in the main process. One worker took 1.03 to 1.29 seconds, a little slower, since the same work now happens in another process plus the cost of passing batches between processes. Two workers, one per core, brought it to 0.61 to 0.73 seconds, 1.3 to 1.7 times faster. On a real machine, start with as many workers as there are spare cores and measure.

## [L3] Threads, precision and devices

Two settings decide how fast the same model runs on the same hardware: how many threads the math uses, and which number format it computes in.

PyTorch runs CPU math on one thread per core by default; `torch.set_num_threads` changes that. For number formats there are three common choices:

- *float32* has 24 bits of precision and is the default.
- *float16* has 11 bits of precision and a maximum of 65,504.
- *bfloat16* ("brain float") keeps float32's 8-bit exponent, and so its range, but only 8 bits of precision.

Half-size numbers halve memory and bandwidth, and on hardware with matrix units for them they multiply far faster. *Autocast* is PyTorch's mixed-precision mode. Inside `torch.autocast`, operations that tolerate low precision, mainly matrix multiplies, run in the smaller format, while the weights and precision-sensitive operations stay in float32.

```python
"""Chapter 2.6: CPU threads, number formats, and mixed precision with autocast."""

import time
from collections.abc import Callable

import torch
from torch import nn


def gflops(n: int, dtype: torch.dtype, repeat: int = 5) -> float:
    a, b = torch.randn(n, n).to(dtype), torch.randn(n, n).to(dtype)
    a @ b  # warm up
    best = min(_time(lambda: a @ b) for _ in range(repeat))
    return 2 * n**3 / best / 1e9


def _time(fn: Callable[[], object]) -> float:
    t0 = time.perf_counter()
    fn()
    return time.perf_counter() - t0


# 1. Threads: PyTorch uses one per core by default
print(f"1. default threads: {torch.get_num_threads()}")
for threads in [1, 2]:
    torch.set_num_threads(threads)
    print(
        f"   float32 matmul 2048 x 2048, {threads} thread(s): {gflops(2048, torch.float32):6.0f} GFLOP/s"
    )

# 2. Smaller formats: what they store and how fast this CPU multiplies them
for dt in [torch.float32, torch.bfloat16, torch.float16]:
    fi = torch.finfo(dt)
    print(
        f"2. {dt!s:<15} bits {fi.bits:>2}, eps {fi.eps:.1e}, max {fi.max:.1e},"
        f" matmul {gflops(2048, dt):6.0f} GFLOP/s"
    )

# 3. What precision costs: matmul error against float64, and two classic failures
g = torch.Generator().manual_seed(0)
a, b = (
    torch.randn(512, 512, generator=g, dtype=torch.float64),
    torch.randn(512, 512, generator=g, dtype=torch.float64),
)
ref = a @ b
for dt in [torch.float32, torch.bfloat16, torch.float16]:
    err = ((a.to(dt) @ b.to(dt)).double() - ref).abs().max() / ref.abs().max()
    print(
        f"3. {dt!s:<15} largest matmul error, relative to the largest entry: {err:.1e}"
    )
print(
    f"   70000 in float16: {torch.tensor(70000.0).half().item()} | 1 + 1/512 in bfloat16: {torch.tensor(1 + 1 / 512).bfloat16().item()}"
)

# 4. autocast runs matrix multiplies in bfloat16 and keeps sensitive ops in float32
model = nn.Sequential(nn.Linear(512, 2048), nn.ReLU(), nn.Linear(2048, 512))
x = torch.randn(4096, 512)
with torch.no_grad():
    full = model(x)
    with torch.autocast("cpu", dtype=torch.bfloat16):
        mixed = model(x)
        t_auto = min(_time(lambda: model(x)) for _ in range(5))
    t_f32 = min(_time(lambda: model(x)) for _ in range(5))
print(
    f"4. weights stay {model[0].weight.dtype}; output under autocast is {mixed.dtype}"
)
print(f"   autocast forward {t_auto * 1000:.1f} ms vs float32 {t_f32 * 1000:.1f} ms")
rel = ((mixed.float() - full).norm() / full.norm()).item()
print(f"   relative difference of the outputs: {rel:.1e}")
```

Output (run 3 of 4):

```text
1. default threads: 2
   float32 matmul 2048 x 2048, 1 thread(s):    174 GFLOP/s
   float32 matmul 2048 x 2048, 2 thread(s):    322 GFLOP/s
2. torch.float32   bits 32, eps 1.2e-07, max 3.4e+38, matmul    296 GFLOP/s
2. torch.bfloat16  bits 16, eps 7.8e-03, max 3.4e+38, matmul   1803 GFLOP/s
2. torch.float16   bits 16, eps 9.8e-04, max 6.6e+04, matmul   2219 GFLOP/s
3. torch.float32   largest matmul error, relative to the largest entry: 4.5e-07
3. torch.bfloat16  largest matmul error, relative to the largest entry: 3.6e-03
3. torch.float16   largest matmul error, relative to the largest entry: 4.1e-04
   70000 in float16: inf | 1 + 1/512 in bfloat16: 1.0
4. weights stay torch.float32; output under autocast is torch.bfloat16
   autocast forward 11.3 ms vs float32 61.0 ms
   relative difference of the outputs: 3.8e-03
```

**Reading it.** Over four runs, one thread multiplied float32 matrices at 169 to 190 GFLOP/s and two threads at 280 to 326, 1.5 to 1.9 times as fast, because a large matrix multiply splits cleanly across cores. One thread here is close to NumPy's one-thread float32 product in chapter [2.3](03-numpy-and-vectorization.md), 166 to 170 GFLOP/s; PyTorch's wheel ships Intel's MKL instead of OpenBLAS, and both libraries use every core unless told otherwise. When comparing libraries, compare their thread counts first.

The bfloat16 line is the surprise: 1,803 to 2,231 GFLOP/s, about six times float32. This CPU reports Intel AMX (Advanced Matrix Extensions) with bfloat16 support in `/proc/cpuinfo`, matrix units that PyTorch's CPU kernels use for bfloat16 multiplies. float16 was fast too in three of the four runs, 1,970 to 2,219 GFLOP/s, and ran at float32 speed in the first, 333 GFLOP/s. When this chapter was first run, with the same PyTorch 2.15.0, float16 always ran at float32 speed (318 to 352 GFLOP/s), so the kernel a 16-bit multiply gets on a CPU depends on the processor and on choices the library makes at run time; this CPU also has AVX-512 instructions for float16. GPUs show the same pattern more strongly: their matrix units run 16-bit formats many times faster than float32. The format you choose decides which hardware you actually use.

Precision is the price. Against a float64 reference, the largest float32 error was 4.5 × 10⁻⁷ of the largest entry, float16's 4.1 × 10⁻⁴ and bfloat16's 3.6 × 10⁻³, in line with their machine epsilons (Part I 1.12). Each 16-bit format fails differently. float16 overflowed at 70,000, which is why float16 training needs loss scaling. bfloat16 has float32's range but rounds 1 + 1/512 to exactly 1, so many small updates added to a large value can vanish; that is why autocast keeps the weights, and the updates applied to them, in float32. Under autocast the network's output came back in bfloat16, within 0.38% of the float32 result, and the forward pass took 10.3 to 12.9 ms instead of 57.0 to 66.6. On this CPU, as on modern GPUs, mixed precision is the normal way to run large models.

The same code reaches a GPU by changing the device: create the model and data on the device chosen in the tensors layer, and use `torch.autocast(device.type, dtype=torch.bfloat16)`.

## [L3] Reproducibility and the classic bugs

A training run should be repeatable: with the same code, data and seed, it should produce the same numbers, so that a change in the result can be traced to a change in the code. `torch.manual_seed` fixes the random initial weights and dropout masks, and a seeded generator fixes the data order. On GPUs, some operations are nondeterministic by default; `torch.use_deterministic_algorithms(True)` makes PyTorch use deterministic versions or raise an error where none exists.

The bugs below are the ones that cost the most time, because most of them do not crash: the model trains, just badly. Each is shown with its symptom.

```python
"""Chapter 2.6: reproducible runs, and five bugs that train silently or crash."""

import warnings

import torch
from torch import nn

gen = torch.Generator().manual_seed(0)
X = torch.randn(512, 4, generator=gen)
y = X @ torch.tensor([1.0, -2.0, 0.5, 3.0]) + 0.1 * torch.randn(512, generator=gen)


def train(seed: int, zero_grad: bool = True, steps: int = 30) -> float:
    torch.manual_seed(seed)  # fixes the initial weights
    model = nn.Linear(4, 1)
    opt = torch.optim.SGD(model.parameters(), lr=0.05)
    for _ in range(steps):
        if zero_grad:
            opt.zero_grad()
        loss = ((model(X).squeeze(1) - y) ** 2).mean()
        loss.backward()
        opt.step()
    return loss.item()


# 1. Same seed, same result; another seed, another result
print(
    f"1. seed 0: {train(0):.10f} | seed 0 again: {train(0):.10f} | seed 1: {train(1):.10f}"
)

# 2. Bug: no zero_grad, so every step uses the sum of all past gradients
print(
    f"2. final loss with zero_grad {train(0):.2e}, without {train(0, zero_grad=False):.2e}"
)

# 3. Bug: evaluating in training mode, where dropout is still active
net = nn.Sequential(nn.Linear(4, 64), nn.ReLU(), nn.Dropout(0.5), nn.Linear(64, 1))
with torch.no_grad():
    a, b = net(X[:1]).item(), net(X[:1]).item()
    net.eval()
    c, d = net(X[:1]).item(), net(X[:1]).item()
print(f"3. train mode: {a:.4f} then {b:.4f} | eval mode: {c:.4f} then {d:.4f}")

# 4. Bug: a (N, 1) prediction against an (N,) target broadcasts to (N, N)
pred = (y + 0.1 * torch.randn(512, generator=gen)).unsqueeze(1)  # a good model's output
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    wrong = nn.functional.mse_loss(pred, y)
right = nn.functional.mse_loss(pred.squeeze(1), y)
print(
    f"4. loss with shapes (512, 1) vs (512,): {wrong:.3f}; after squeeze: {right:.3f}"
)
print("   warning:", str(caught[0].message).split(". This")[0] if caught else None)

# 5. Bug: changing in place a tensor that backward still needs
w = torch.ones(3, requires_grad=True)
h = w.exp()  # backward of exp needs exp's output
h.add_(1)  # ...which this overwrites
try:
    h.sum().backward()
except RuntimeError as err:
    print("5.", str(err).split(";")[0])

# 6. Bug: summing loss tensors keeps every step's graph alive
total = torch.tensor(0.0)
model = nn.Linear(4, 1)
for _ in range(3):
    total = total + ((model(X).squeeze(1) - y) ** 2).mean()
print(
    f"6. running total still tracks gradients: {total.requires_grad}; use loss.item() for logging"
)
```

Output (identical on a second run):

```text
1. seed 0: 0.0504993908 | seed 0 again: 0.0504993908 | seed 1: 0.0375120007
2. final loss with zero_grad 5.05e-02, without 1.58e+01
3. train mode: 0.3195 then -0.0821 | eval mode: 0.4528 then 0.4528
4. loss with shapes (512, 1) vs (512,): 28.904; after squeeze: 0.010
   warning: Using a target size (torch.Size([512])) that is different to the input size (torch.Size([512, 1]))
5. one of the variables needed for gradient computation has been modified by an inplace operation: [torch.FloatTensor [3]], which is output 0 of Exp, is at version 1
6. running total still tracks gradients: True; use loss.item() for logging
```

**Reading it.** Seed 0 gave the same loss to ten decimal places both times, and seed 1 a different one, because only the initial weights changed. Reporting results from a single seed hides that spread; serious comparisons report several seeds.

The five bugs:

1. **No `zero_grad`.** The loss ended at 15.8 instead of 0.05. Each step used the sum of every gradient so far, so the steps grew until training went off course. Nothing crashed.
2. **Evaluating in training mode.** With dropout active, the same input gave 0.3195 and then −0.0821; after `net.eval()` it gave 0.4528 both times. Forgetting `eval()` makes validation scores noisy and too pessimistic, and forgetting `train()` afterwards silently turns dropout off for the rest of training.
3. **Shapes that broadcast.** A prediction of shape (512, 1) against a target of shape (512,) broadcast to a 512 × 512 grid of every prediction against every target, giving a loss of 28.9 for a model whose real error is 0.010. PyTorch's `mse_loss` warns about it, but a hand-written `((pred - y) ** 2).mean()` gives no warning at all. Chapter [2.3](03-numpy-and-vectorization.md) met the same bug in NumPy.
4. **In-place changes to saved tensors.** The backward pass of `exp` reuses its output, and `add_` overwrote it. Autograd tracks a version counter on every tensor and refused to compute a wrong gradient. This one at least crashes, with a message that names the operation.
5. **Accumulating loss tensors.** Adding losses to a running total keeps every step's graph alive, so memory grows through an epoch. Log `loss.item()`, a plain Python number, instead.

A quick defence against most of these is to train on a handful of examples first. A working model drives the training loss on 10 examples to nearly zero; if it cannot, look for one of these bugs before tuning anything.

## [L4] Under the hood

Three internals explain most of PyTorch's behaviour and memory use.

- **Storage.** A tensor is a view into a flat block of memory, its *storage*, described by a shape, a stride per dimension and an offset, exactly as in NumPy (chapter [2.3](03-numpy-and-vectorization.md)). Slicing, transposing and `view` create new descriptions of the same storage.
- **Saved tensors.** To compute gradients, the backward pass needs values from the forward pass: the input of each linear layer, the output of each ReLU. Autograd keeps these *saved tensors* alive from the forward pass until backward runs. That, not the parameters, is usually where training memory goes, and it grows with the batch size.
- **Custom functions.** A `torch.autograd.Function` defines a forward and a backward by hand. Use one when the automatic gradient is numerically poor, or when the operation has no gradient of its own (rounding, for example) and you want to substitute one.

```python
"""Chapter 2.6: under the hood: storage and strides, saved tensors, a custom autograd Function."""

import torch
from torch import nn

torch.manual_seed(0)

# 1. A tensor is a view into a flat storage: sizes, strides and an offset
x = torch.arange(6.0).view(2, 3)
col = x[:, 1]
print(
    f"1. x: shape {tuple(x.shape)}, strides {x.stride()}, storage {x.untyped_storage().nbytes()} bytes"
)
same = col.untyped_storage().data_ptr() == x.untyped_storage().data_ptr()
print(
    f"   x[:, 1]: shape {tuple(col.shape)}, strides {col.stride()},"
    f" offset {col.storage_offset()}, same storage: {same}"
)

# 2. The forward pass saves tensors for backward; that is where training memory goes
model = nn.Sequential(
    nn.Linear(512, 1024),
    nn.ReLU(),
    nn.Linear(1024, 1024),
    nn.ReLU(),
    nn.Linear(1024, 1),
)
param_ptrs = {p.data_ptr() for p in model.parameters()}
saved: list[tuple[bool, int]] = []  # (is it a parameter?, bytes)


def pack(t: torch.Tensor) -> torch.Tensor:
    saved.append((t.data_ptr() in param_ptrs, t.numel() * t.element_size()))
    return t


for batch in [256, 1024]:
    saved.clear()
    with torch.autograd.graph.saved_tensors_hooks(pack, lambda t: t):
        loss = model(torch.randn(batch, 512)).pow(2).mean()
    nodes, stack = set(), [loss.grad_fn]
    while stack:
        n = stack.pop()
        if n is not None and n not in nodes:
            nodes.add(n)
            stack.extend(f for f, _ in n.next_functions)
    acts = sum(b for is_param, b in saved if not is_param) / 2**20
    print(
        f"2. batch {batch:>4}: {len(nodes)} graph nodes, {len(saved)} saved tensors,"
        f" {acts:.1f} MiB of them activations"
    )
params = sum(p.numel() * p.element_size() for p in model.parameters())
print(f"   the parameters themselves: {params / 2**20:.1f} MiB")


# 3. A custom autograd Function: softplus log(1 + e^x) written to avoid overflow
class StableSoftplus(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x: torch.Tensor) -> torch.Tensor:  # type: ignore[override]
        ctx.save_for_backward(x)
        return torch.clamp(x, min=0) + torch.log1p(torch.exp(-x.abs()))

    @staticmethod
    def backward(ctx, grad_out: torch.Tensor) -> torch.Tensor:  # type: ignore[override]
        (x,) = ctx.saved_tensors
        return grad_out * torch.sigmoid(x)  # d/dx log(1 + e^x) = sigmoid(x)


big = torch.tensor([100.0], requires_grad=True)
naive = torch.log(1 + torch.exp(big))
naive.backward()
print(
    f"3. naive float32 at x=100: value {naive.item()}, gradient {big.grad.item() if big.grad is not None else None}"
)
big.grad = None
stable = StableSoftplus.apply(big)
stable.backward()
print(
    f"   StableSoftplus at x=100: value {stable.item()}, gradient {big.grad.item() if big.grad is not None else None}"
)
probe = torch.randn(20, dtype=torch.float64, requires_grad=True)
print(
    f"   gradcheck against finite differences: {torch.autograd.gradcheck(StableSoftplus.apply, (probe,))}"
)
```

Output:

```text
1. x: shape (2, 3), strides (3, 1), storage 24 bytes
   x[:, 1]: shape (2,), strides (3,), offset 1, same storage: True
2. batch  256: 16 graph nodes, 8 saved tensors, 4.5 MiB of them activations
2. batch 1024: 16 graph nodes, 8 saved tensors, 18.0 MiB of them activations
   the parameters themselves: 6.0 MiB
3. naive float32 at x=100: value inf, gradient nan
   StableSoftplus at x=100: value 100.0, gradient 1.0
   gradcheck against finite differences: True
```

**Reading it.** The 2 × 3 tensor of float32 sits in 24 bytes of storage. Its column `x[:, 1]` is a new view of the same storage: it starts 1 element in (the offset) and steps 3 elements per row (the stride). No data was copied.

The graph of the three-layer network has 16 nodes, whatever the batch size, but the activations saved for backward grew from 4.5 MiB at batch 256 to 18.0 MiB at batch 1024, exactly four times. That works out to about 18 KB per example, roughly the input of every layer and the output of every ReLU, in float32 (the count includes a tensor shared by two nodes twice). The parameters take 6.0 MiB whatever the batch. For large models, memory is dominated by saved activations, which is why the usual remedies act on them: smaller batches, 16-bit activations (the previous layer), or *activation checkpointing* (`torch.utils.checkpoint`), which saves fewer tensors and recomputes the rest during backward.

The naive softplus log(1 + eˣ) overflowed at x = 100 in float32: e¹⁰⁰ is about 2.7 × 10⁴³, far above float32's maximum of 3.4 × 10³⁸. The value became infinite and the gradient, eˣ/(1 + eˣ) = ∞/∞, became NaN. One NaN in one gradient spreads to every weight at the next update. The rewritten form max(x, 0) + log(1 + e^(−|x|)) never exponentiates a large number and gives 100.0, and the hand-written backward returns sigmoid(x) = 1.0. `torch.autograd.gradcheck` compared that backward with finite differences in float64 and passed. PyTorch's built-in `nn.functional.softplus` already guards against this overflow; write your own Function only when no built-in does what you need, and always gradcheck it.

## [L4] torch.compile

In eager mode PyTorch runs each operation as soon as Python reaches it: one kernel call per operation, each reading its inputs from memory and writing its output back. `torch.compile`, added in PyTorch 2.0, traces a function into a graph and generates fused code for it. It works in two parts. *Dynamo* captures the Python function as a graph of tensor operations. *Inductor* generates code for that graph: C++ with vector instructions on a CPU, and Triton kernels on a GPU. Fusing a chain of elementwise operations into one loop removes two costs at once: the Python and dispatch overhead of each operation, and the memory traffic of every intermediate result.

Compiling is not free. The first call pays the compile time, a change of input shape can trigger a recompile, and Python code that depends on tensor values causes a *graph break*, splitting the function into several graphs with eager Python in between. The script measures all of this on three chains of elementwise operations at four sizes, then on a training step of the small fare network.

```python
"""Chapter 2.6: torch.compile: measured speedups, compile cost, and graph breaks."""

import csv
import os
import tempfile
import time
from collections.abc import Callable
from functools import partial

# A fresh compiler cache, so first-call times include real compilation
os.environ["TORCHINDUCTOR_CACHE_DIR"] = tempfile.mkdtemp()

import torch
from torch import nn

torch.manual_seed(0)


def relu_chain(x: torch.Tensor) -> torch.Tensor:
    y = x
    for _ in range(8):
        y = torch.relu(y * 1.01 + 0.1) * 0.9 + x * 0.05
    return y


def gelu_chain(x: torch.Tensor) -> torch.Tensor:
    y = x
    for _ in range(4):
        y = nn.functional.gelu(y * 1.01 + 0.1) + x * 0.05
    return y


def tanh_chain(x: torch.Tensor) -> torch.Tensor:
    y = x
    for _ in range(8):
        y = torch.tanh(y * 1.01 + 0.1) * 0.9 + x * 0.05
    return y


def best_us(fn: Callable[[], object], repeat: int) -> float:
    fn()
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return 1e6 * min(times)


# 1. Eager against compiled, one fresh static compile per function and size
rows = []
for f in [relu_chain, gelu_chain, tanh_chain]:
    for n in [1_000, 100_000, 1_000_000, 16_000_000]:
        torch._dynamo.reset()
        x = torch.randn(n)
        compiled = torch.compile(f, dynamic=False)
        t0 = time.perf_counter()
        out = compiled(x)
        first = time.perf_counter() - t0
        assert torch.allclose(out, f(x), atol=1e-5)
        reps = 50 if n <= 100_000 else 7
        eager = best_us(partial(f, x), reps)
        comp = best_us(partial(compiled, x), reps)
        rows.append(
            (f.__name__, n, round(eager, 1), round(comp, 1), round(eager / comp, 2))
        )
        print(
            f"1. {f.__name__:<10} n={n:>10,}: eager {eager:>10.1f} us, compiled {comp:>10.1f} us,"
            f" speedup {eager / comp:5.2f}x (first call {first:.1f} s)"
        )
with open("ch2_6_compile.csv", "w", newline="") as fh:
    csv.writer(fh).writerows(
        [("function", "n", "eager_us", "compiled_us", "speedup"), *rows]
    )

# 2. A training step of the small fare network from earlier in the chapter
X, y = torch.randn(256, 8), torch.randn(256, 1)


def step(
    run: Callable[[torch.Tensor], torch.Tensor], opt: torch.optim.Optimizer
) -> None:
    opt.zero_grad()
    nn.functional.mse_loss(run(X), y).backward()
    opt.step()


for label in ["eager", "compiled"]:
    torch._dynamo.reset()
    torch.manual_seed(0)
    model = nn.Sequential(
        nn.Linear(8, 32), nn.ReLU(), nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 1)
    )
    run = torch.compile(model) if label == "compiled" else model
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    for _ in range(5):
        step(run, opt)  # includes compilation for the compiled model
    print(
        f"2. training step, {label:<8}: {best_us(partial(step, run, opt), 200):6.1f} us"
    )


# 3. Graph breaks: Python that depends on tensor values splits the graph
def branchy(x: torch.Tensor) -> torch.Tensor:
    y = torch.relu(x) * 2
    if y.sum() > 0:  # needs the value of a tensor, so Dynamo must leave the graph
        y = y - 1
    return y.exp()


torch._dynamo.reset()
report = torch._dynamo.explain(branchy)(torch.randn(100))
print(f"3. graphs {report.graph_count}, graph breaks {report.graph_break_count}")
print(
    "   reason:",
    report.break_reasons[0].reason.splitlines()[0] if report.break_reasons else None,
)
```

Output (run 4 of 4):

```text
1. relu_chain n=     1,000: eager       62.8 us, compiled       11.8 us, speedup  5.32x (first call 10.8 s)
1. relu_chain n=   100,000: eager      441.5 us, compiled       45.6 us, speedup  9.68x (first call 0.8 s)
1. relu_chain n= 1,000,000: eager    12979.5 us, compiled      428.2 us, speedup 30.31x (first call 0.8 s)
1. relu_chain n=16,000,000: eager   306397.8 us, compiled     9626.2 us, speedup 31.83x (first call 0.7 s)
1. gelu_chain n=     1,000: eager       83.9 us, compiled       18.8 us, speedup  4.46x (first call 0.9 s)
1. gelu_chain n=   100,000: eager      259.9 us, compiled      272.6 us, speedup  0.95x (first call 0.9 s)
1. gelu_chain n= 1,000,000: eager     4764.6 us, compiled     2341.1 us, speedup  2.04x (first call 0.8 s)
1. gelu_chain n=16,000,000: eager   177216.5 us, compiled    39044.8 us, speedup  4.54x (first call 0.8 s)
1. tanh_chain n=     1,000: eager       71.9 us, compiled       32.9 us, speedup  2.18x (first call 0.9 s)
1. tanh_chain n=   100,000: eager      429.0 us, compiled     1154.4 us, speedup  0.37x (first call 0.9 s)
1. tanh_chain n= 1,000,000: eager     8295.7 us, compiled    11624.1 us, speedup  0.71x (first call 0.8 s)
1. tanh_chain n=16,000,000: eager   292537.3 us, compiled   184253.7 us, speedup  1.59x (first call 1.1 s)
2. training step, eager   :  314.1 us
2. training step, compiled:  538.2 us
3. graphs 2, graph breaks 1
   reason: generic_jump TensorVariable()
```

![torch.compile on a CPU: up to 32 times faster, or nearly three times as slow. ch2_6_compile.csv · run 4 of 4 of ch2_6_compile.py, PyTorch 2.15.0 on the two-core CPU](images/06-2-torch-compile-on-a-cpu-up.png)

*ch2\_6\_compile.csv · run 4 of 4 of ch2\_6\_compile.py, PyTorch 2.15.0 on the two-core CPU*

**Reading it.** The ReLU chain is the case compiling was made for: 48 cheap operations (six in each of eight rounds) on the same data. At 1,000 elements the eager version spends its time in per-operation overhead, and compiling cut 63 µs to 12. At 16 million elements eager mode writes and rereads a 64 MB intermediate tensor 48 times, and the single fused loop ran 32 to 44 times faster over four runs. The GELU chain gained 3.6 to 5.1 times at the smallest and largest sizes and less in between: 0.95 to 1.28 times at 100,000 elements and 1.6 to 4.0 at a million. The tanh chain was compiled into code that ran slower than eager mode at 100,000 elements in every run, taking two to three times as long (0.36 to 0.45 times), and at 1,000,000 in two of the four runs (0.66 to 1.10 times). We did not dig into the generated code; the lesson is that compiling is an experiment, not a switch.

The first compile of the run took 9.9 to 18.1 seconds, most of it starting up the compiler itself, and each later compile about 1 second. For a long training job that is nothing; for a script that runs for ten seconds it is the whole budget. Inductor caches compiled code on disk, which is why this script points it at a fresh directory: otherwise a rerun would hide the compile cost.

The tiny training step got slower when compiled, 397 to 647 µs against 311 to 425 eager, slower in every run, because a network of three small layers leaves little to fuse and the compiled path adds its own overhead. Compiling pays off on models and tensors large enough that memory traffic and kernel count dominate, which on GPUs is the common case. The graph-break report shows why the `if` mattered: comparing `y.sum() > 0` needs the actual value of a tensor, so Dynamo ended the first graph there, ran the branch in Python, and started a second graph. Each break costs a round trip to Python and blocks fusion across it; `torch._dynamo.explain` and the `TORCH_LOGS=graph_breaks` environment variable find them. Write tensor-valued conditions as tensor operations, such as `torch.where`, when the code is meant to be compiled.

## Summary

- A tensor is an array with a dtype, a shape and a device. Defaults differ from NumPy's: floats are float32. `torch.from_numpy` shares memory with the array, while `torch.tensor` copies.
- Autograd records operations on tensors with `requires_grad=True`, and `backward()` fills `.grad` by the chain rule. Gradients accumulate, so zero them every step. Check hand-written gradients against finite differences or `gradcheck`.
- The training loop is always the same four calls: `zero_grad`, forward plus loss, `backward`, `step`. The 1,377-parameter network reached the same validation error as the correct linear model, 0.507 euros, just above the 0.5 noise floor.
- Save `state_dict`s, not pickled modules. Since PyTorch 2.6, `torch.load` refuses arbitrary objects by default, because unpickling can run code.
- A `DataLoader` calls `__getitem__` once per item. For data in memory, slicing whole batches was about 45 times faster. For expensive items, worker processes help, here 1.6 times with two workers.
- Formats decide speed. On this CPU, bfloat16 matrix multiplies ran about six times faster than float32 thanks to AMX units. Autocast uses them while keeping the weights in float32; bfloat16 loses small increments and float16 overflows above 65,504.
- Seeds make runs repeatable. The silent killers are a missing `zero_grad`, a forgotten `eval()`, shapes that broadcast, in-place changes to saved tensors, and loss tensors kept for logging.
- Training memory is mostly saved activations, which grow with the batch size: here 4.5 MiB at batch 256 against 6.0 MiB of parameters.
- `torch.compile` fuses operations and removes overhead. It ran a chain of cheap operations up to 44 times faster, but it made a tanh chain and a tiny training step slower. Measure before adopting it, and remove graph breaks from code you compile.

## Cheat sheet

| Task | Code |
| --- | --- |
| Create | `torch.tensor(data)`, `torch.zeros(2, 3)`, `torch.randn(2, 3, generator=g)` |
| From and to NumPy | `torch.from_numpy(a)` (shared), `torch.tensor(a)` (copy), `t.numpy()` |
| dtype and device | `t.float()`, `t.to(torch.bfloat16)`, `t.to(device)` |
| Pick a device | `torch.accelerator.current_accelerator() if torch.accelerator.is_available() else torch.device("cpu")` |
| Reshape | `t.view(3, 4)` (no copy), `t.reshape(12)` (copies if needed), `t.unsqueeze(1)`, `t.squeeze(1)` |
| Gradients | `x.requires_grad_()`, `loss.backward()`, `x.grad`, `torch.no_grad()`, `t.detach()` |
| Model | `nn.Sequential(nn.Linear(8, 32), nn.ReLU(), nn.Linear(32, 1))`, or subclass `nn.Module` |
| Training step | `opt.zero_grad(); loss = loss_fn(model(x), y); loss.backward(); opt.step()` |
| Modes | `model.train()` for training, `model.eval()` plus `torch.no_grad()` for evaluation |
| Data | `DataLoader(ds, batch_size=64, shuffle=True, generator=g, num_workers=2)` |
| Save and load | `torch.save(model.state_dict(), p)`, `model.load_state_dict(torch.load(p))` |
| Seeds | `torch.manual_seed(0)`, `torch.use_deterministic_algorithms(True)` |
| Threads | `torch.get_num_threads()`, `torch.set_num_threads(n)` |
| Mixed precision | `with torch.autocast(device.type, dtype=torch.bfloat16):` |
| Custom gradient | subclass `torch.autograd.Function`, then `torch.autograd.gradcheck` |
| Compile | `torch.compile(model)`, `torch._dynamo.explain(fn)(x)`, `TORCH_LOGS=graph_breaks` |

## Exercises

The answer sketches cite `ch2_6_exercise_check.py`, whose saved output is `ch2_6_exercise_check.out`.

**L2.**

1. Multiply a tensor made with `torch.from_numpy(np.ones(3))` by `torch.ones(3)`. What dtype is the result, and how do you make it float32?
2. Use autograd to compute the derivative of sin(x) · x² at x = 1, and compare it with the formula you get by hand.
3. How many parameters does `nn.Linear(784, 128)` have? And a network 784 → 128 → 64 → 10 with ReLUs between the layers?

**L3.**

4. Show that summing the gradients of four batches of 64 (each loss divided by 4) gives the same gradient as one batch of 256. When is this trick useful?
5. Estimate the memory needed to train a 7-billion-parameter model with AdamW in float32, counting weights, gradients and optimizer state. Check what state AdamW keeps on a small model.
6. Time one training step of the 1,377-parameter fare network with one thread and with two. Explain the result.

**L4.**

7. Write a straight-through rounding function: round in the forward pass, pass the gradient through unchanged in the backward pass. Compare its gradient with that of `torch.round`.
8. Rewrite the `branchy` function from the compile layer so that `torch.compile` captures it as one graph, and check that it gives the same result.

**Answer sketches.**

1. Type promotion picks the wider type: float64 times float32 gives float64 (check line 1). Convert once at the boundary with `.float()`, or build the array as float32 in NumPy, so that the whole model runs in float32.
2. The derivative is 2x sin(x) + x² cos(x), which at x = 1 is 2 sin 1 + cos 1. Autograd and the formula agree to 12 decimals: 2.223244275484 (check line 2).
3. A linear layer has in × out weights plus out biases: 784 × 128 + 128 = 100,480. The network adds 128 × 64 + 64 = 8,256 and 64 × 10 + 10 = 650, for 109,386 in all (check line 3).
4. The two gradients differ by at most 8.9 × 10⁻⁸, float32 rounding (check line 4). Dividing each loss by 4 makes the sum equal to the mean over 256. This is *gradient accumulation*: it trains with an effective batch larger than fits in memory, by calling `backward` several times before one `step`. It is also why forgetting `zero_grad` is so easy: accumulation is the default.
5. AdamW keeps `exp_avg` and `exp_avg_sq`, two tensors the size of each parameter, plus a step count (check line 5). In float32 that is 4 bytes of weights, 4 of gradients and 8 of moments per parameter: 16 bytes, so 7 × 10⁹ parameters need 112 GB before counting any activations. This arithmetic is why large models train in mixed precision and shard their optimizer state across many devices (Part XVIII).
6. Over four runs one thread took 276 to 348 µs and two threads 300 to 387 µs, slower in every run (check line 6). Each operation on a 256 × 32 tensor is too small to split usefully, so the second thread adds coordination cost and no speed. Threads pay off on large operations such as the 2048 × 2048 matrix multiply of the precision layer.
7. `torch.round` has a gradient of zero almost everywhere, so nothing before it can learn (check line 7: \[0.0, 0.0, 0.0\]). The straight-through version returns the incoming gradient unchanged, \[1.0, 1.0, 1.0\]. This is how quantization-aware training and some discrete models pass gradients through steps that have no useful derivative.
8. Replace the Python `if` with `torch.where(y.sum() > 0, y - 1, y)`. The condition stays a tensor, so no value has to come back to Python: zero graph breaks and the same result (check line 8). Note that `torch.where` computes both branches, which is fine when they are cheap.

## Interview questions

**L2. What is the difference between `torch.tensor(a)` and `torch.from_numpy(a)`?** `torch.tensor` copies the data; `torch.from_numpy` shares the NumPy array's memory, so changing one changes the other. `from_numpy` also keeps NumPy's dtype, usually float64.

**L2. Why do we call `optimizer.zero_grad()` in every step?** Because `backward` adds to existing `.grad` values instead of replacing them. Without clearing, each step would use the sum of all past gradients. The accumulation is deliberate, for gradient accumulation across batches.

**L2. What do `model.train()` and `model.eval()` change?** The behaviour of layers that act differently during training: dropout is active only in training mode, and batch normalization uses batch statistics in training and running averages in evaluation. They do not turn off gradient tracking; that is `torch.no_grad()`.

**L2. How do you save a model safely?** Save its `state_dict` with `torch.save` and load it into a freshly built model with `load_state_dict(torch.load(path))`. Loading pickled objects can run arbitrary code, which is why `torch.load` defaults to `weights_only=True` since 2.6.

**L3. Your training loss is falling but much more slowly than expected. What do you check?** That `zero_grad` is called, that the loss compares tensors of the same shape, the learning rate, that the model is in training mode, that inputs are scaled, and whether the model can overfit 10 examples. A model that cannot overfit a tiny set has a bug.

**L3. What are bfloat16 and float16, and when do you use each?** Both are 16 bits. float16 has more precision (11 bits) but a maximum of 65,504, so it needs loss scaling to train. bfloat16 keeps float32's range with 8 bits of precision, so it trains without scaling but loses small increments. Use whichever the hardware accelerates, through autocast, with the weights kept in float32.

**L4. Where does GPU memory go during training, and how do you reduce it?** Weights, gradients, optimizer state (two moments for Adam) and saved activations. The activations grow with batch size and depth. Reduce them with smaller batches, mixed precision, activation checkpointing, or by sharding parameters and optimizer state across devices.

**L4. How does `torch.compile` speed up a model, and when does it not help?** Dynamo captures the Python code as a graph and Inductor generates fused kernels, removing per-operation overhead and intermediate memory traffic. It helps least for small models dominated by fixed costs, for operations already served by tuned library kernels, and for code full of graph breaks. Its first call also pays the compile time.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | [Learn the Basics](https://docs.pytorch.org/tutorials/beginner/basics/intro.html), PyTorch tutorials | The official path through tensors, datasets, models, autograd, the optimization loop and saving. |
| L2 | [Reproducibility](https://docs.pytorch.org/docs/2.15/notes/randomness.html), PyTorch 2.15 notes | Seeds, deterministic algorithms, and seeding DataLoader workers. |
| L3 | [Autograd mechanics](https://docs.pytorch.org/docs/2.15/notes/autograd.html), PyTorch 2.15 notes | Saved tensors, in-place operations and the version counter that caught bug 4. |
| L3 | [Serialization semantics](https://docs.pytorch.org/docs/2.15/notes/serialization.html), PyTorch 2.15 notes | `state_dict`s and the `weights_only` loader in detail. |
| L4 | [Introduction to torch.compile](https://docs.pytorch.org/tutorials/intermediate/torch_compile_tutorial.html) | Speedups, graph breaks and how to work around data-dependent control flow. |
| L4 | [PyTorch: An Imperative Style, High-Performance Deep Learning Library](https://arxiv.org/abs/1912.01703), Paszke et al. (2019) | The design of eager, define-by-run PyTorch. |
| L4 | [PyTorch 2: Faster Machine Learning Through Dynamic Python Bytecode Transformation and Graph Compilation](https://pytorch.org/assets/pytorch2-2.pdf), Ansel et al., ASPLOS 2024 | How Dynamo and Inductor work, by their authors. |
| L2 | [PyTorch 2.15 release blog](https://pytorch.org/blog/pytorch-2-15-release-blog/) | What changed in the version used here, released 28 October 2026. |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.5 Visualization](05-visualization.md) · [2.7 Rust from zero →](07-rust-from-zero.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>

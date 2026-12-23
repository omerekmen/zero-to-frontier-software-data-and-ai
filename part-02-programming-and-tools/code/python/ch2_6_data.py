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

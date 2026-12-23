"""Chapter 1.9, L5: optimizer memory at scale, and grid search versus random search.

Run:  python3 ch1_9_tuning.py
Writes ch1_9_memory.csv for the chapter's chart.
"""
import numpy as np

# --- 1. Bytes per parameter of model state, and what ZeRO partitioning leaves per GPU ------
params, gpus = 7.5e9, 64            # the worked example of Rajbhandari et al. (2020)
configs = [
    # name, weights, gradients, optimizer state (bytes per parameter)
    ("fp32 SGD", 4, 4, 0),
    ("fp32 SGD + momentum", 4, 4, 4),
    ("fp32 Adam", 4, 4, 8),
    ("mixed-precision Adam", 2, 2, 12),        # fp32 master weights + m + v
    ("mixed precision + 8-bit Adam states", 2, 2, 6),  # fp32 master weights + 1-byte m and v
]
print(f"1. Model-state memory per GPU for a {params / 1e9:.1f}B-parameter model (GB = 1e9 bytes)")
print("   configuration                         bytes/param   per GPU, plain data parallel")
rows = []
for name, w, g, s in configs:
    per = w + g + s
    print(f"   {name:<37} {per:11d}   {per * params / 1e9:8.1f} GB")
    rows.append((name, per * params / 1e9))
w, g, s = 2, 2, 12
zero = [("ZeRO stage 1: optimizer state split", w + g + s / gpus),
        ("ZeRO stage 2: + gradients split", w + (g + s) / gpus),
        ("ZeRO stage 3: + parameters split", (w + g + s) / gpus)]
print(f"   mixed-precision Adam partitioned over {gpus} GPUs:")
for name, per in zero:
    print(f"   {name:<37} {per:11.4f}   {per * params / 1e9:8.2f} GB")
    rows.append((name, per * params / 1e9))
with open("ch1_9_memory.csv", "w") as fh:
    fh.write("configuration,gb_per_gpu\n")
    for name, gb in rows:
        fh.write(f"{name},{gb:.2f}\n")

# --- 2. Grid search versus random search -----------------------------------------------------
# Loss depends strongly on one hyperparameter (a) and weakly on the others, as in
# Bergstra and Bengio (2012). Each repetition draws a new optimum uniformly in the unit cube.
rng = np.random.default_rng(12)
reps = 20_000
side = np.array([1, 3, 5]) / 6
print(f"\n2. Grid search versus random search with the same number of trials, mean over {reps:,} random optima")
print("   loss = (a - a*)^2 + 0.01 * (sum of squared errors in the other hyperparameters)")
print("   hyperparameters   trials   grid: values of a, mean best loss   random: values of a, mean best loss   random better")
for dims in [2, 4]:
    trials = 3**dims
    grid = np.array(np.meshgrid(*[side] * dims, indexing="ij")).reshape(dims, -1).T
    weights = np.array([1.0] + [0.01] * (dims - 1))
    opt = rng.random((reps, 1, dims))
    grid_best = (((grid[None] - opt) ** 2) @ weights).min(axis=1)
    random_best = (((rng.random((reps, trials, dims)) - opt) ** 2) @ weights).min(axis=1)
    print(f"   {dims:15d}   {trials:6d}   {3:5d}, {grid_best.mean():.5f}{'':>22}{trials:5d}, {random_best.mean():.5f}"
          f"{'':>18}{np.mean(random_best < grid_best):6.1%}")

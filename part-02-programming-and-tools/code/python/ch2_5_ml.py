"""Chapter 2.5: the three charts every model needs: learning curves, confusion matrix, residuals."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

# 1. A classifier with more features (100) than training rows (60) will overfit
rng = np.random.default_rng(1)
n_train, n_val, n_test, p = 60, 2_000, 2_000, 100
w_true = np.zeros(p)
w_true[:5] = [2, -2, 1.5, -1.5, 1]  # only five features matter
X = rng.normal(size=(n_train + n_val + n_test, p))
y = (rng.random(len(X)) < 1 / (1 + np.exp(-X @ w_true))).astype(float)
Xtr, Xva, Xte = np.split(X, [n_train, n_train + n_val])
ytr, yva, yte = np.split(y, [n_train, n_train + n_val])


def log_loss(X: np.ndarray, y: np.ndarray, w: np.ndarray) -> float:
    z = X @ w
    return float(np.mean(np.logaddexp(0, z) - y * z))


w = np.zeros(p)
train_curve, val_curve, best_w = [], [], w.copy()
for epoch in range(3_000):
    w -= 0.1 * Xtr.T @ (1 / (1 + np.exp(-Xtr @ w)) - ytr) / n_train
    train_curve.append(log_loss(Xtr, ytr, w))
    val_curve.append(log_loss(Xva, yva, w))
    if val_curve[-1] == min(val_curve):
        best_w = w.copy()
best = int(np.argmin(val_curve))
print(f"1. best validation loss {val_curve[best]:.3f} after {best + 1} epochs")
print(
    f"   after 3000 epochs: train {train_curve[-1]:.4f}, validation {val_curve[-1]:.3f}"
)

# 2. Confusion matrix of the early-stopped model on the untouched test set
pred = (Xte @ best_w > 0).astype(float)
cm = np.array([[np.sum((yte == t) & (pred == q)) for q in (0, 1)] for t in (0, 1)])
tn, fp, fn, tp = cm.ravel()
print(f"2. confusion matrix [[TN FP] [FN TP]] = {cm.tolist()}")
print(
    f"   accuracy {(tp + tn) / cm.sum():.3f}, precision {tp / (tp + fp):.3f},"
    f" recall {tp / (tp + fn):.3f}"
)
overfit_acc = np.mean((Xte @ w > 0) == yte)
oracle_acc = np.mean((Xte @ w_true > 0) == yte)
print(
    f"   test accuracy after 3000 epochs {overfit_acc:.3f}; true weights {oracle_acc:.3f}"
)

# 3. Residuals of two fare models: without and with the city
rides = pl.read_parquet("data/rides.parquet").sample(5_000, seed=0)
km, fare = rides["distance_km"].to_numpy(), rides["fare_eur"].to_numpy()
city = rides["city"].to_numpy()
names = sorted(set(city))
A1 = np.column_stack([np.ones_like(km), km])  # one line for all cities
onehot = np.column_stack([city == c for c in names]).astype(float)
A2 = np.column_stack([onehot, onehot * km[:, None]])  # a line per city
fits = {}
for label, A in [("distance only", A1), ("distance and city", A2)]:
    coef, *_ = np.linalg.lstsq(A, fare, rcond=None)
    fitted = A @ coef
    fits[label] = (fitted, fare - fitted)
    print(
        f"3. {label:<17}: residual std {np.std(fare - fitted, ddof=A.shape[1]):.3f} euros"
    )
_, res1 = fits["distance only"]
means = {c: round(float(res1[city == c].mean()), 2) for c in names}
print("   mean residual by city, distance-only model:", means)

# 4. The figure
fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(10, 7.5), layout="constrained")
epochs = np.arange(1, 3_001)
a.plot(epochs, train_curve, label="training")
a.plot(epochs, val_curve, label="validation")
a.axvline(best + 1, color="0.5", linestyle="--", linewidth=1)
a.annotate(
    f"best: epoch {best + 1}",
    (best + 1, val_curve[best]),
    (60, 1.0),
    arrowprops={"arrowstyle": "->", "color": "0.5"},
)
a.set(
    xscale="log",
    title="Learning curves: validation loss turns up",
    xlabel="Epoch (log scale)",
    ylabel="Log loss",
)
a.legend()

b.imshow(cm, cmap="Blues")
for (i, j), count in np.ndenumerate(cm):
    b.text(
        j,
        i,
        f"{count}",
        ha="center",
        va="center",
        color="white" if count > cm.max() / 2 else "black",
        fontsize=14,
    )
b.set(
    xticks=[0, 1],
    yticks=[0, 1],
    xticklabels=["predicted 0", "predicted 1"],
    yticklabels=["true 0", "true 1"],
)
b.set_title("Confusion matrix, test set")

for ax, label in [(c, "distance only"), (d, "distance and city")]:
    fitted, res = fits[label]
    for k, name in enumerate(names):
        mask = city == name
        ax.scatter(fitted[mask], res[mask], s=4, alpha=0.4, color=f"C{k}", label=name)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(
        title=f"Residuals, model with {label}",
        xlabel="Fitted fare (euros)",
        ylabel="Residual (euros)",
        ylim=(-3, 3),
    )
c.legend(markerscale=3, fontsize=8, ncols=2)
fig.savefig("figures/ch2_5_ml.png", dpi=120)
plt.close(fig)
print("4. saved figures/ch2_5_ml.png")

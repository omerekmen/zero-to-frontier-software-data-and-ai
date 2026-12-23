"""Chapter 1.9, L6: full-batch gradient descent on a small network runs at the edge of stability.

A 3-hidden-layer tanh network fits a smooth target by full-batch gradient descent on mean squared
error. Every 50 steps the script measures the sharpness, the largest eigenvalue of the Hessian, by
power iteration on Hessian-vector products (central differences of the analytic gradient).
Run:  python3 ch1_9_edge_of_stability.py      (about 20 seconds)
Writes ch1_9_sharpness.csv for the chapter's chart.
"""
import numpy as np

rng = np.random.default_rng(1)
n, d = 500, 10
widths = [d, 64, 64, 64, 1]
X = rng.normal(size=(n, d))
y = np.sin(X @ rng.normal(size=d)) + 0.5 * np.cos(2 * X @ rng.normal(size=d))
shapes = [(widths[i], widths[i + 1]) for i in range(len(widths) - 1)]
sizes = [a * b for a, b in shapes]


def unpack(p):
    out, o = [], 0
    for (a, b), s in zip(shapes, sizes):
        out.append(p[o:o + s].reshape(a, b))
        o += s
    return out


def loss_grad(p):
    Ws = unpack(p)
    acts, h = [X], X
    for W in Ws[:-1]:
        h = np.tanh(h @ W)
        acts.append(h)
    r = (h @ Ws[-1]).ravel() - y
    g = r[:, None] / n
    grads = [None] * len(Ws)
    grads[-1] = acts[-1].T @ g
    delta = g @ Ws[-1].T
    for i in range(len(Ws) - 2, -1, -1):              # backpropagation through the tanh layers
        delta = delta * (1 - acts[i + 1] ** 2)
        grads[i] = acts[i].T @ delta
        delta = delta @ Ws[i].T
    return 0.5 * np.mean(r**2), np.concatenate([gr.ravel() for gr in grads])


def sharpness(p, u, iters=20, eps=1e-4):
    """Largest Hessian eigenvalue by power iteration, warm-started from u."""
    u = u / np.linalg.norm(u)
    for _ in range(iters):
        hv = (loss_grad(p + eps * u)[1] - loss_grad(p - eps * u)[1]) / (2 * eps)
        lam, u = u @ hv, hv / np.linalg.norm(hv)
    return lam, u


p0 = np.concatenate([rng.normal(size=s) / np.sqrt(a) for (a, b), s in zip(shapes, sizes)])
steps = 4_000
print(f"network {widths}, {p0.size:,} parameters, {n} points; full-batch gradient descent for {steps:,} steps")
print("   step size   2/step   sharpness at start   peak (step)    mean over last 1,000 steps   "
      "final loss   steps where the loss rose")
with open("ch1_9_sharpness.csv", "w") as fh:
    fh.write("eta,step,sharpness,loss\n")
    for eta in [0.02, 0.05, 0.1]:
        p, u = p0.copy(), rng.normal(size=p0.size)
        log, rises, prev = [], 0, np.inf
        for k in range(steps + 1):
            L, g = loss_grad(p)
            rises += L > prev
            prev = L
            if k % 50 == 0:
                s, u = sharpness(p, u)
                log.append((k, s, L))
                fh.write(f"{eta},{k},{s:.3f},{L:.6f}\n")
            p -= eta * g
        ks, ss, _ = map(np.array, zip(*log))
        peak = ss.argmax()
        print(f"   {eta:9.2f}   {2 / eta:6.0f}   {ss[0]:18.2f}   {ss[peak]:5.2f} ({ks[peak]:5,d})   "
              f"{ss[ks >= steps - 1000].mean():26.2f}   {L:10.5f}   {rises:25,d}")

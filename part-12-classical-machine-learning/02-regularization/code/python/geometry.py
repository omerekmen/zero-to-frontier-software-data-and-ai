"""The constrained view in two dimensions: where the least-squares contours first touch
the lasso's diamond |w1| + |w2| <= t and ridge's disc w1^2 + w2^2 <= t^2.

Loss contours are ellipses (w - w_ls)^T A (w - w_ls) = c around the least-squares point.
Writes geometry.csv (the parameters) for the chapter's figure."""

import numpy as np

w_ls = np.array([1.6, 0.6])  # the unconstrained least-squares solution
A = np.array([[1.0, 0.5], [0.5, 1.0]])  # X^T X / n for two features correlating at 0.5
t = 1.0  # the budget on the weights


def loss(w: np.ndarray) -> np.ndarray:
    d = w - w_ls
    return np.einsum("...i,ij,...j->...", d, A, d)


theta = np.linspace(0, 2 * np.pi, 720_001)
disc = t * np.column_stack([np.cos(theta), np.sin(theta)])
diamond = (
    disc / np.abs(disc).sum(axis=1, keepdims=True) * t
)  # radial map onto |w1|+|w2| = t
for name, pts in [("ridge (disc)", disc), ("lasso (diamond)", diamond)]:
    k = int(np.argmin(loss(pts)))
    print(
        f"{name:16s} touches at w = ({pts[k, 0]:.3f}, {pts[k, 1]:.3f}), loss {loss(pts)[k]:.3f}"
    )
np.savetxt(
    "geometry.csv",
    [[w_ls[0], w_ls[1], A[0, 0], A[0, 1], A[1, 1], t]],
    delimiter=",",
    header="w1_ls,w2_ls,a11,a12,a22,t",
    comments="",
    fmt="%g",
)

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

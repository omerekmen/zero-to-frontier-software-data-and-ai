"""Chapter 2.6: checks for the answer sketches to the exercises."""

import math
import time

import numpy as np
import torch
from torch import nn

torch.manual_seed(0)

# Exercise 1: type promotion between float64 and float32
a = torch.from_numpy(np.ones(3))
b = torch.ones(3)
print(
    f"1. float64 * float32 -> {(a * b).dtype}; after .float(): {(a.float() * b).dtype}"
)

# Exercise 2: d/dx sin(x) x^2 at x = 1
x = torch.tensor(1.0, dtype=torch.float64, requires_grad=True)
(torch.sin(x) * x**2).backward()
exact = 2 * math.sin(1) + math.cos(1)
print(
    f"2. autograd {x.grad.item() if x.grad is not None else None:.12f}, formula {exact:.12f}"
)

# Exercise 3: parameter counts
mlp = nn.Sequential(
    nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 10)
)
print(
    f"3. Linear(784, 128): {sum(p.numel() for p in mlp[0].parameters()):,}; whole MLP: {sum(p.numel() for p in mlp.parameters()):,}"
)

# Exercise 4: four accumulated batches of 64 equal one batch of 256
X, y = torch.randn(256, 8), torch.randn(256, 1)
net = nn.Linear(8, 1)
nn.functional.mse_loss(net(X), y).backward()
full = net.weight.grad.clone() if net.weight.grad is not None else None
net.zero_grad()
for k in range(4):
    (
        nn.functional.mse_loss(net(X[64 * k : 64 * (k + 1)]), y[64 * k : 64 * (k + 1)])
        / 4
    ).backward()
assert full is not None and net.weight.grad is not None
print(
    f"4. largest difference between the two gradients: {(full - net.weight.grad).abs().max().item():.1e}"
)

# Exercise 5: memory for training a 7-billion-parameter model with AdamW in float32
opt = torch.optim.AdamW(net.parameters())
net(X).sum().backward()
opt.step()
state = opt.state[net.weight]
print(f"5. AdamW state per parameter tensor: {sorted(state)}")
n = 7e9
print(
    f"   weights {4 * n / 1e9:.0f} GB + gradients {4 * n / 1e9:.0f} GB + two moments {8 * n / 1e9:.0f} GB = {16 * n / 1e9:.0f} GB"
)

# Exercise 6: do threads help a tiny training step?
small = nn.Sequential(
    nn.Linear(8, 32), nn.ReLU(), nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 1)
)
sopt = torch.optim.AdamW(small.parameters())


def step() -> None:
    sopt.zero_grad()
    nn.functional.mse_loss(small(X), y).backward()
    sopt.step()


for threads in [1, 2]:
    torch.set_num_threads(threads)
    for _ in range(20):
        step()
    times = []
    for _ in range(300):
        t0 = time.perf_counter()
        step()
        times.append(time.perf_counter() - t0)
    print(f"6. tiny training step with {threads} thread(s): {1e6 * min(times):.0f} us")


# Exercise 7: straight-through rounding
class RoundSTE(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x: torch.Tensor) -> torch.Tensor:  # type: ignore[override]
        return torch.round(x)

    @staticmethod
    def backward(ctx, grad_out: torch.Tensor) -> torch.Tensor:  # type: ignore[override]
        return grad_out  # pretend rounding was the identity


v = torch.tensor([0.3, 1.7, -2.4], requires_grad=True)
torch.round(v).sum().backward()
plain = v.grad.tolist() if v.grad is not None else None
v.grad = None
RoundSTE.apply(v).sum().backward()
print(
    f"7. gradient through torch.round: {plain}; through RoundSTE: {v.grad.tolist() if v.grad is not None else None}"
)


# Exercise 8: the branch as a tensor operation, so the graph does not break
def branchy(x: torch.Tensor) -> torch.Tensor:
    y = torch.relu(x) * 2
    if y.sum() > 0:
        y = y - 1
    return y.exp()


def branch_free(x: torch.Tensor) -> torch.Tensor:
    y = torch.relu(x) * 2
    y = torch.where(y.sum() > 0, y - 1, y)
    return y.exp()


torch._dynamo.reset()
inp = torch.randn(100)
report = torch._dynamo.explain(branch_free)(inp)
print(
    f"8. graph breaks: {report.graph_break_count}; same result: {torch.allclose(branch_free(inp), branchy(inp))}"
)

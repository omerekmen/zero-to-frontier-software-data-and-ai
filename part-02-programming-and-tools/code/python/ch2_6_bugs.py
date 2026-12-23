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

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

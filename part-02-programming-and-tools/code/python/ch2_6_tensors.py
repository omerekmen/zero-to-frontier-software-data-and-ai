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

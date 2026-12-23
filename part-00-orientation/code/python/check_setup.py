"""Check that the Python side of your workstation is ready (file: check_setup.py)."""
import platform
import sys

import numpy as np
import sklearn

print(f"Python       {platform.python_version()} on {platform.system()} {platform.machine()}")
print(f"NumPy        {np.__version__}")
print(f"scikit-learn {sklearn.__version__}")

# A tiny end-to-end test: solve a least-squares problem and check the answer.
X = np.array([[1.0, 1.0], [1.0, 2.0], [1.0, 3.0]])
y = np.array([1.0, 2.0, 3.0])
w, *_ = np.linalg.lstsq(X, y, rcond=None)
assert np.allclose(w, [0.0, 1.0]), w
print("Linear algebra works: fitted y = 0 + 1 * x")

# Optional: is a GPU visible to PyTorch?
try:
    import torch
    print(f"PyTorch      {torch.__version__}; CUDA GPU available: {torch.cuda.is_available()}")
except ImportError:
    print("PyTorch      not installed yet (needed from Part XIII; see the GPU section)")

sys.exit(0)

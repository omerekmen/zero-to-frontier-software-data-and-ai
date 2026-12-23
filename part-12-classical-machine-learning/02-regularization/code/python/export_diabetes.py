"""Write the raw diabetes data to diabetes.csv for the Rust crate (10 features, then the target)."""

import numpy as np
from sklearn.datasets import load_diabetes

d = load_diabetes(scaled=False)
np.savetxt(
    "diabetes.csv",
    np.column_stack([d.data, d.target]),
    delimiter=",",
    fmt="%.10g",
    header="age,sex,bmi,bp,s1,s2,s3,s4,s5,s6,target",
    comments="",
)
print(
    f"wrote diabetes.csv: {d.data.shape[0]} rows, {d.data.shape[1]} features + target"
)

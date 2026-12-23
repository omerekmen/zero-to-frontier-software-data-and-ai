"""How many rows does PCA need? 50 components from a sample of the pictures of clothes, and the
share of the variance of 10,000 new pictures that they keep."""

import numpy as np
from sklearn.decomposition import PCA

from data import clothes

if __name__ == "__main__":
    x, _ = clothes("train")
    new, _ = clothes("t10k")
    order = np.random.default_rng(0).permutation(len(x))
    total = ((new - new.mean(axis=0)) ** 2).sum()
    print("pictures to fit   variance of new pictures kept by 50 components")
    for n in (100, 300, 1_000, 3_000, 10_000, 30_000, 60_000):
        pca = PCA(50, random_state=0).fit(x[order[:n]])
        lost = ((new - pca.inverse_transform(pca.transform(new))) ** 2).sum()
        print(f"{n:15,d}   {1 - lost / total:.1%}")

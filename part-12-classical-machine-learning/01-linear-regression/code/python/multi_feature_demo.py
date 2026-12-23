"""Recover known weights from synthetic data, then compare with scikit-learn."""
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from linear_regression import fit_lstsq, predict

rng = np.random.default_rng(seed=0)
n, d = 1_000, 3
true_w = np.array([4.0, 2.0, -3.0, 0.5])          # intercept, then 3 feature weights
X = rng.normal(size=(n, d))
y = true_w[0] + X @ true_w[1:] + rng.normal(scale=1.0, size=n)   # noise sd = 1

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=0)

w = fit_lstsq(X_train, y_train)
print("from scratch:", np.round(w, 3))

model = LinearRegression().fit(X_train, y_train)
print("scikit-learn:", np.round(np.r_[model.intercept_, model.coef_], 3))

y_pred = model.predict(X_test)
print(f"test RMSE = {mean_squared_error(y_test, y_pred) ** 0.5:.3f}")
print(f"test R2   = {r2_score(y_test, y_pred):.3f}")
print("max |difference| between the two:", np.abs(predict(w, X_test) - y_pred).max())

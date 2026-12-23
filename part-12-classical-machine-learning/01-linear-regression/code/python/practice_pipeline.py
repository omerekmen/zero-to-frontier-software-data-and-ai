"""A realistic workflow: preprocessing pipeline, held-out evaluation, then inference."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Synthetic housing data: the true model is linear in log(price)
rng = np.random.default_rng(seed=42)
n = 2_000
df = pd.DataFrame({
    "size_m2": rng.uniform(40, 200, n),
    "age_years": rng.uniform(0, 60, n),
    "city": rng.choice(["Ankara", "Istanbul", "Izmir"], n),
})
city_effect = df["city"].map({"Ankara": 0.0, "Istanbul": 0.35, "Izmir": 0.15})
log_price = (11.0 + 0.008 * df["size_m2"] - 0.004 * df["age_years"]
             + city_effect + rng.normal(0, 0.1, n))
df["price"] = np.exp(log_price)

train, test = train_test_split(df, test_size=0.25, random_state=0)  # split FIRST

# 1) Prediction: scaler and encoder are fitted on training data only, inside the pipeline
features = ["size_m2", "age_years", "city"]
prep = ColumnTransformer([
    ("num", StandardScaler(), ["size_m2", "age_years"]),
    ("cat", OneHotEncoder(drop="first"), ["city"]),      # drop one level: no dummy trap
])
model = make_pipeline(prep, LinearRegression())
model.fit(train[features], np.log(train["price"]))

pred_price = np.exp(model.predict(test[features]))
baseline = np.full(len(test), np.exp(np.log(train["price"]).mean()))
print(f"test MAE, model:    {mean_absolute_error(test['price'], pred_price):>10,.0f}")
print(f"test MAE, baseline: {mean_absolute_error(test['price'], baseline):>10,.0f}")

# 2) Inference: coefficients with standard errors and 95% confidence intervals
ols = smf.ols("np.log(price) ~ size_m2 + age_years + C(city)", data=train).fit()
table = pd.DataFrame({"coef": ols.params, "std err": ols.bse,
                      "ci low": ols.conf_int()[0], "ci high": ols.conf_int()[1]})
print(table.round(4).to_string())

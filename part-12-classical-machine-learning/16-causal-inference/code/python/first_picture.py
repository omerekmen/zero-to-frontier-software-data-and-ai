"""The job programme: what its members earned, what the losers of the lottery earned, and what
everybody else earned."""

import data
from trial import compare

rows = data.programme()
print("mean earnings in dollars")
years = rows.groupby("group")[["re74", "re75", "re78"]].mean()
print(years.round(0).to_string())
print(rows.groupby("group").size().to_dict())
for others in ("survey", "losing lot"):
    part = rows[rows["group"].isin(["programme", others])]
    effect = compare(part["re78"].to_numpy(), (part["group"] == "programme").to_numpy())
    low, high = effect.interval()
    print(
        f"programme minus {others}: {effect.value:,.0f} ({low:,.0f} to {high:,.0f})",
        end="",
    )
    print(f", p = {effect.p_value():.3f}")
print("\nwho they were")
table = rows.groupby("group")[["age", "educ", "black", "marr", "nodegree"]].mean()
print(table.round(2).to_string())
idle = rows.assign(idle=rows["re74"] == 0).groupby("group")["idle"].mean()
print("no earnings at all in 1974:", idle.round(2).to_dict())
long = (
    years.set_axis([1974, 1975, 1978], axis=1)
    .reset_index()
    .melt("group", var_name="year")
)
long.round(0).to_csv("first_picture.csv", index=False)

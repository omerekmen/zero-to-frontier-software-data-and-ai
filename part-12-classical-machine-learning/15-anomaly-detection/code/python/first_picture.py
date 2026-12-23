"""The first picture: taxi passengers in New York. On which days was something strange?"""

import numpy as np
import pandas as pd

import data

EVENTS = {
    "2014-07-04": "Independence Day",
    "2014-07-05": "the day after",
    "2014-09-01": "Labor Day",
    "2014-11-27": "Thanksgiving",
    "2014-11-28": "the day after",
    "2014-12-24": "Christmas Eve",
    "2014-12-25": "Christmas",
    "2014-12-26": "the day after",
    "2015-01-01": "New Year's Day",
    "2015-01-02": "the day after",
    "2015-01-19": "Martin Luther King Day",
    "2015-01-27": "blizzard",
    "2015-01-28": "the day after",
}
rides = data.taxis()
count, time = rides["value"], rides["timestamp"].dt
print(f"{len(rides):,} half hours, {count.min():,} to {count.max():,} passengers")
z = (count - count.mean()) / count.std()
print(f"further than 3 standard deviations from the mean: {(z.abs() > 3).sum()}")

slot = [time.day_of_week, time.hour, time.minute]  # the same half hour of the week
usual = count.groupby(slot).transform("median")
spread = 1.4826 * (count - usual).abs().groupby(slot).transform("median")
z = (count - usual) / spread
print(f"further than 3 from the usual value for the time: {(z.abs() > 3).sum()}")
days = z.abs().groupby(time.date).median()
print("\nmedian distance over the 48 half hours of a day, the 13 strangest days")
for day, score in days.nlargest(13).items():
    print(
        f"  {pd.Timestamp(str(day)):%a %d %b}  {score:5.2f}  {EVENTS.get(str(day), '')}"
    )

top = int(count.argmax())
hour = slice(top - 2, top + 4)
print(f"\nthe largest value, {count[top]:,}, and its neighbours")
for when, value, normal in zip(
    rides["timestamp"][hour], count[hour], usual[hour], strict=True
):
    print(f"  {when:%a %d %b %H:%M} {value:7,}  usual {normal:7,.0f}")

table = pd.DataFrame({"day": range(len(days)), "score": days.to_numpy().round(3)})
table["name"] = [EVENTS.get(str(day), "") for day in days.index]
table.to_csv("first_picture.csv", index=False)
half_hour = 2 * time.hour + time.minute // 30
tuesday, storm = time.day_of_week == 1, time.date.astype(str) == "2015-01-27"
others = count[tuesday & ~storm].groupby(half_hour[tuesday & ~storm])
curve = (
    others.quantile(np.array([0.1, 0.5, 0.9]))
    .unstack()
    .set_axis(["low", "middle", "high"], axis=1)
)
curve["storm"] = count[storm].to_numpy()
curve.rename_axis("half_hour").round().astype(int).to_csv("storm.csv")
evening = curve.loc[38]
print(
    f"\nstorm, 19:00: {evening['storm']:,.0f} passengers, usual {evening['middle']:,.0f}"
)
similar = count.between(evening["storm"] - 1000, evening["storm"] + 1000)
print(
    f"days with a number within 1,000 of it: {time.date[similar].nunique()} of {len(days)}"
)

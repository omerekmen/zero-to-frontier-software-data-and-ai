# 2. We count money in cents

- **Status:** accepted on 2024-05-06, written down on 2026-11-30
- **Who:** Oscar, Marta
- **Code:** rides/prices.py

## Context

On the list in the morning, three rides cost 10.30 EUR together. On the list
in the evening, the same three rides stood in another order, and cost
10.299999999999999 EUR. Marta looked for the missing cent for two hours.
Computers write 4.10 in halves, quarters and eighths, and it does not fit
exactly.

## Decision

Inside of our programs, money is always a whole number of cents. Only the last
line before a person turns it into euros.

## Not chosen

- **Numbers with a point** (`float`): This is where the trouble came from.
- **`Decimal`:** It would be right, too. But then the phone, the database and
  the bank would each need something of this kind, and they do not have the
  same one.

## Consequences

- Good: Every sum is right, in every order.
- Bad: Somebody will read 525 and think of 525 euros. So the name of every
  field says `cents`, or the currency stands next to it.
- Bad: We cannot have a price below one cent.

## Look again when

We open in a country where the money has no cents, or three digits behind the
point.

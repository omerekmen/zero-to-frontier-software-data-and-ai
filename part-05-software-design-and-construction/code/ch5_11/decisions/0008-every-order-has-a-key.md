# 8. Every order has a key

- **Status:** accepted on 2026-01-21, written down on 2026-11-30
- **Who:** Oscar
- **Code:** rides/orders.py

## Context

The road loses letters. If the answer is lost, the phone asks again, and then
two cars come.

## Decision

The phone invents a key for every wish. If a key comes for the second time,
the door gives the old answer.

## Not chosen

- **Never ask again:** Of 1,000 guests, 108 stood in the rain without a car.
- **To compare the orders:** Two people at the same hotel may really want two
  cars.

## Consequences

- Good: Asking twice does no harm.
- Bad: We have to remember every key, and we have not decided yet for how
  long.

## Look again when

The table of the keys is larger than the table of the rides.

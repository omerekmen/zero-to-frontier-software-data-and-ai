# 11. Money is a whole number of the smallest coin

- **Status:** accepted on 2026-12-21
- **Supersedes:** 2
- **Who:** Clara, Marta, Oscar
- **Code:** rides/prices.py

## Context

In May, we open in Tunis. A dinar has 1,000 millimes, and not 100. Whoever
counts in hundredths cannot write a price of 4.255 dinars. Page 2 has said
that this day would come. Its reason is still true: numbers with a point lose
a little in a sum.

## Decision

Money stays a whole number, but of the smallest coin of its country. It always
comes with its currency, and a table says how many digits stand behind the
point: two for the euro, three for the dinar, none for the yen.

## Not chosen

- **Numbers with a point, now that cents do not fit any more:** Then the
  trouble from page 2 comes back.
- **To count everything in thousandths:** The bank wants cents, and somebody
  would forget to divide.

## Consequences

- Good: The next country is one more line in a table.
- Bad: `525` alone does not mean anything any more. Every sum needs to know
  its currency.
- Bad: The app and the program of the hotel get one more field.

## Look again when

We need a price that is smaller than the smallest coin, for example for a
single metre.

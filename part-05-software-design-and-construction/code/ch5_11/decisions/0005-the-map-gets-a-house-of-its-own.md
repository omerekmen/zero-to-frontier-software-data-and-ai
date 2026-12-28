# 5. The map gets a house of its own

- **Status:** accepted on 2025-11-24, written down on 2026-11-30
- **Supersedes:** 4
- **Who:** Lena, the team of the map
- **Code:** rides/maps.py

## Context

There are eleven cities now. The map needs 9 GB of memory, and all the rest
needs 600 MB. When we deliver a new bill, everything has to start again, and
the map needs four minutes for this. We deliver three times a day. A faster
start and a second copy of the program did not help, because both of them load
the same 9 GB.

## Decision

The map becomes a program of its own, on computers of its own. We ask it over
the network.

## Not chosen

- **More memory for everybody:** Then we would pay for 9 GB on six computers,
  and use them on one.
- **A map on the disk:** We have measured it. A price would take two seconds.

## Consequences

- Good: We can deliver a bill, and nobody has to wait for the map.
- Good: The team of the map delivers on its own days.
- Bad: The map can be away while everything else is there. Then we show the
  last price that we know.
- Bad: There is one more program that somebody has to get up for at night.

## Look again when

The map needs less than 1 GB again.

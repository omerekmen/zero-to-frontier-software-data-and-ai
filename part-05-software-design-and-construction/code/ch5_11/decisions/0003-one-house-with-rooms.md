# 3. One house with rooms

- **Status:** accepted on 2025-02-10, written down on 2026-11-30
- **Who:** Oscar, Lena
- **Code:** rides/__init__.py

## Context

We are three teams with one program. Everybody was changing everything, and
after a change of the bills, the map did not work any more. Two of us wanted a
program of its own for every part.

## Decision

It stays one program. Inside of it, every part gets a room with one front
door, and a guard looks after every change.

## Not chosen

- **A house for every part:** With three teams, nobody waits for anybody. We
  would only get roads, keys and alarms, and nobody who has time for them.
- **To go on like this:** In a year, nobody would have dared to change
  anything.

## Consequences

- Good: There is one delivery, and one place to look when something is wrong.
- Good: A room can move out later, because its walls are already there.
- Bad: If one part eats up all the memory, everything falls over.
- Bad: The guard says no at the worst moments, and somebody has to defend it.

## Look again when

Two teams wait for each other for more than one day in a week.

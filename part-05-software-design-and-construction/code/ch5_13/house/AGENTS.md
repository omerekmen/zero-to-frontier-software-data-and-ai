# Rides: what you cannot see in the code

## How you know that you have finished

- Run `pytest -q` and `mypy --strict .` after every step. Show what they have said, not only that they are green.
- Never change `tests/` or `nights/` to make something green. If a test looks wrong to you, stop and tell us.

## What has been decided

- Money is an `int`, in cents. Lengths are metres. The reasons are in `decisions/`, one page each.
- `old/night.py` still runs every night. Do not copy its style.
- We say *guest*, *ride* and *driver*. All words are in `docs/words.md`.

## Ask Fatma first

- Before a new package, a new door in the API, and everything that sends out money, mails or messages.

## What has gone wrong before

- Nobody may see the ride of somebody else. If you show anything about a ride, write a test with a second guest.

## If it does not work

- Say so. "This cannot be done, because ..." after ten minutes is good work here.

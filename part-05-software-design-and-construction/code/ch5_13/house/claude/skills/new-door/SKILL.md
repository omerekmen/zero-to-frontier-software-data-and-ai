---
name: new-door
description: Adds a door (an endpoint) to the API of Rides, or changes one. Use it for every new path, and for every change of what a path takes or gives back.
---

1. Look into `openapi.json`. Is there already a door that does nearly the same? If so, stop and show it to us.
2. Write the new door into `openapi.json` first, with one example for every answer, also for 403 and 404.
3. Run `python tools/compat.py`. It says whether an old app would notice the change. If it would, stop and ask.
4. Write two tests: one with the guest whose ride it is, and one with somebody else.
5. Only now write the code, until both are green.

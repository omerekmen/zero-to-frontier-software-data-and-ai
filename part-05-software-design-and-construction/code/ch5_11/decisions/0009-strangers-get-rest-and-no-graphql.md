# 9. Strangers get REST, and no GraphQL

- **Status:** accepted on 2026-01-26, written down on 2026-11-30
- **Who:** Oscar, Lena, and Nuno from the hotel
- **Code:** rides/door.py

## Context

Nuno and other strangers want to order cars with their own programs. We do not
know them, and we cannot help everybody.

## Decision

They get four addresses with JSON, and a description in the form of OpenAPI.

## Not chosen

- **GraphQL:** It is good for many different screens of our own. For
  strangers, one line has to be enough for a first try. And we would have to
  build limits, because one question can ask for everything.
- **gRPC:** Nuno would have to install tools before he could ask anything.

## Consequences

- Good: Nuno had his first car after ten minutes.
- Bad: Our own app gets more than it needs, and asks twice for some of its
  screens.

## Look again when

We have five different screens of our own, or somebody waits for an address
for more than two weeks.

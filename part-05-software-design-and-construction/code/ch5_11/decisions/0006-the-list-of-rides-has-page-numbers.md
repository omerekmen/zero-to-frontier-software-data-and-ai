# 6. The list of rides has page numbers

- **Status:** superseded by 7 on 2026-01-19, written down on 2026-11-30
- **Who:** Lena

## Context

Ana has more rides than fit on her screen.

## Decision

The app asks for page 1, page 2 and so on, with 20 rides on each of them.

## Not chosen

- **All rides at once:** Some guests have two thousand.

## Consequences

- Good: Everybody understands it at once.
- Bad: The list moves while somebody reads it, but this seemed to be a rare
  case.

## Look again when

Programs read the list, and not only people.

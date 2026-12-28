# 7. Bookmarks instead of page numbers

- **Status:** accepted on 2026-01-19, written down on 2026-11-30
- **Supersedes:** 6
- **Who:** Lena, Oscar
- **Code:** rides/door.py

## Context

Strangers read our list with programs now. When a new ride comes, all pages
move, and one ride appears twice. When one disappears, another one is never
seen. In our game with 1,000 guests, every one of them got a wrong list.

## Decision

Every page ends with a bookmark: *continue after this ride*.

## Not chosen

- **Page numbers, and the list stands still for ten minutes:** Then a new ride
  is missing for ten minutes.

## Consequences

- Good: No ride comes twice, and none is missing.
- Good: The last page is as fast as the first one.
- Bad: Nobody can jump to page 17.

## Look again when

Somebody really needs page 17.

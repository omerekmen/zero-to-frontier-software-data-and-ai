"""Six ways to break a promise that your structure relies on. Only the first one complains."""

import bisect
import math


class Ticket:
    """A key that can change. Do not do this."""

    def __init__(self, number: int) -> None:
        self.number = number

    def __hash__(self) -> int:
        return hash(self.number)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Ticket) and self.number == other.number


if __name__ == "__main__":
    table = {4711: "umbrella", 4718: "phone"}
    try:
        for number in table:
            table[number + 1] = "a copy"
    except RuntimeError as error:
        print("a table changes while we walk through it:", error)

    numbers = [2, 4, 6, 7, 8]
    for number in numbers:
        if number % 2 == 0:
            numbers.remove(number)
    print("remove all even numbers from 2 4 6 7 8:  ", numbers)

    ticket = Ticket(4711)
    tickets = {ticket}
    ticket.number = 4712
    print("the key changes. Is it in the set?       ", ticket in tickets, len(tickets))

    shelf = [30, 10, 20, 40, 50]
    here = bisect.bisect_left(shelf, 10)
    print("10 in a shelf that is not sorted:        ", shelf[here] == 10)

    print("sorted, but one of them is not a number: ", sorted([3.0, math.nan, 1.0]))

    print(
        "three keys, one entry:                   ",
        dict(zip((1, 1.0, True), "abc", strict=True)),
    )

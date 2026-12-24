"""An answer that changes, although nobody has touched it. This is the blackboard of Paula."""

# Ben's rides on Friday evening: when each one began, and its kilometres
rides = [("18:05", 5), ("18:40", 12), ("19:50", 3), ("20:15", 7), ("20:50", 14)]


def kilometres(ride: tuple[str, int]) -> int:
    return ride[1]


def first_ride() -> tuple[str, int]:
    return rides[0]


def longest_rides() -> list[tuple[str, int]]:
    rides.sort(key=kilometres, reverse=True)
    return rides[:2]


def longest_rides_on_paper() -> list[tuple[str, int]]:
    return sorted(rides, key=kilometres, reverse=True)[:2]


if __name__ == "__main__":
    print("Ben began at", first_ride()[0])
    print("his longest rides:", longest_rides())
    print("Ben began at", first_ride()[0])

    rides.sort()  # everything back into its order, and now the other function
    print()
    print("Ben began at", first_ride()[0])
    print("his longest rides:", longest_rides_on_paper())
    print("Ben began at", first_ride()[0])

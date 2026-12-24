"""The Little Museum books a whole day, and wants one price."""

from week.trips import Ride, Trip

if __name__ == "__main__":
    there_and_back = Trip((Ride(5), Ride(5)))
    day = Trip((there_and_back, Ride(12), there_and_back))
    booked: list[Ride | Trip] = [Ride(5), there_and_back, day]
    for name, thing in zip(["one ride", "a trip", "a day"], booked, strict=True):
        print(f"{name:8} {thing.price() / 100:6.2f} euros")

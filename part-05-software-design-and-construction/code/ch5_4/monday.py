"""The new map comes from Boston, and speaks of miles."""

from week.maps import Map, MilesAhead, MilesMap


def price(map_: Map, start: str, end: str) -> int:
    """What a ride costs. This function is older than the new map."""
    return 325 + 95 * map_.km(start, end)


if __name__ == "__main__":
    service = MilesAhead()
    new_map = MilesMap(service)
    print("they say:", service.find_route(["museum", "airport"]))
    print("we hear: ", new_map.km("museum", "airport"), "km")
    print("price:   ", price(new_map, "museum", "airport") / 100, "euros")

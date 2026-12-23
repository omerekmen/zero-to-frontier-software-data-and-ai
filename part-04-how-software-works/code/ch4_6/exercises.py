"""The answers of the exercises 2, 3, 4, 8, 11 and 12, computed."""

from ipaddress import IPv4Address, IPv4Interface, IPv4Network

from internet import Route, Router, Wire, gossip

print("2.  a film of 4 GB at 50 Mbit per second:", f"{4e9 * 8 / 50e6 / 60:.0f} minutes")

network = IPv4Interface("172.16.37.200/20").network
print("3. ", network, "from", network[0], "to", network[-1], network.num_addresses)
for other in ("172.16.40.1", "172.16.50.1"):
    print("   ", other, "is a neighbour:", IPv4Address(other) in network)

table = {
    "10.0.0.0/8": "A",
    "10.1.0.0/16": "B",
    "10.1.128.0/17": "C",
    "10.1.2.0/24": "D",
}
for address in ("10.1.2.3", "10.1.200.3", "10.2.2.3", "8.8.8.8"):
    fitting = [n for n in map(IPv4Network, table) if IPv4Address(address) in n]
    best = max(fitting, key=lambda n: n.prefixlen, default=None)
    print("4. ", address, "goes to", table[str(best)] if best else "nobody")

print("8.  in 3 ms, light travels", f"{0.003 * 299_792:.0f} km", end="")
print(f", which is {0.003 * 299_792 / 1.609:.0f} miles")

window, there_and_back, size = 4e6, 0.28, 1e12
speed = window / there_and_back
print(f"11. {speed / 1e6:.1f} MB per second, {size / speed / 3600:.1f} hours", end="")
print(f"; the wire alone would need {size / 1.25e9 / 60:.0f} minutes")
print(f"    on its way: {1.25e9 * there_and_back / 1e6:.0f} MB")


OWNERS = {
    IPv4Network("198.51.100.0/24"): "centre"
}  # signed, and the same for everybody


class Careful(Router):
    """Believes a neighbour only if the owner of the network is at the end of the chain."""

    def believes(self, network: IPv4Network, chain: list[str]) -> bool:
        return OWNERS.get(network) == chain[-1]


def map_with(kind: type[Router]) -> Router:
    lisbon, porto = kind("lisbon", "203.0.113.1"), kind("porto", "192.0.2.3")
    centre = kind("centre", "198.51.100.1", "198.51.100.0/24")
    porto.networks.append(IPv4Network("198.51.100.0/25"))
    Wire(lisbon, porto, ms=3)
    Wire(lisbon, centre, ms=17)
    gossip([lisbon, porto, centre])
    return lisbon


for kind in (Router, Careful):
    way = map_with(kind).look_up(IPv4Address("198.51.100.10")) or Route(None, [])
    print(f"12. {kind.__name__:8} sends the packet by {' > '.join(way.chain)}")

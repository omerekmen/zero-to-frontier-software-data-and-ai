"""Is this address a neighbour? And which entry of a table wins?"""

from ipaddress import IPv4Address, IPv4Interface, IPv4Network


def bits(address: IPv4Address) -> str:
    return ".".join(f"{byte:08b}" for byte in address.packed)


def neighbours(me: IPv4Interface, *others: str) -> None:
    print(f"{bits(me.ip)}  {me.ip} asks")
    print(f"{bits(me.netmask)}  the first {me.network.prefixlen} bits decide")
    for other in map(IPv4Address, others):
        there = "a neighbour" if other in me.network else "far away"
        print(f"{bits(other)}  {other} is {there}")


def describe(network: IPv4Network) -> None:
    first, last = network[0], network[-1]
    print(f"{network}: {first} to {last}, {network.num_addresses} addresses")


def winner(table: dict[str, str], address: str) -> None:
    fitting = [n for n in map(IPv4Network, table) if IPv4Address(address) in n]
    best = max(fitting, key=lambda network: network.prefixlen)
    print(f"{address:14}{len(fitting)} entries fit, {best} wins: {table[str(best)]}")


neighbours(IPv4Interface("192.168.1.20/24"), "192.168.1.30", "198.51.100.10")
print()
describe(IPv4Interface("10.20.5.70/26").network)
print()
TABLE = {
    "0.0.0.0/0": "out into the internet",
    "10.0.0.0/8": "to the office",
    "10.20.0.0/16": "to the data centre",
    "10.20.5.64/26": "to the databases",
}
for goal in ("10.20.5.70", "10.20.5.130", "10.9.9.9", "198.51.100.10"):
    winner(TABLE, goal)

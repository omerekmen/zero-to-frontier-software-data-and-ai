"""A core with three attachments, and one of them is broken. And how a real program does it."""

from pathlib import Path

import pytest
from _pytest.config import default_plugins, essential_plugins

from machine.core import Core, Order

HERE = Path(__file__).parent


def main() -> None:
    core = Core(HERE / "machine" / "attachments")
    print("attachments:", ", ".join(core.attachments))
    for order in (
        Order("castle", 15, 2.1),
        Order("airport", 23, 6.9),
        Order("airport", 0, 6.9, raining=True),
        Order("castle", 1, 2.1, raining=True),
    ):
        when = f"{order.hour:02}:00" + (", rain" if order.raining else "")
        print(f"  {order.goal:8} {when:12} {core.price(order) / 100:6.2f} EUR")
    for name, why in core.switched_off.items():
        print(f"switched off: {name}, because of {why}")

    print(f"\npytest {pytest.__version__} brings {len(default_plugins)} attachments")
    print("  it cannot work without:", ", ".join(essential_plugins))


if __name__ == "__main__":
    main()

"""A kitchen machine: a small core with a socket, and everything else is an attachment."""

from collections.abc import Callable
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


@dataclass(frozen=True)
class Order:
    goal: str
    hour: int
    km: float
    raining: bool = False


type Attachment = Callable[[Order, int], int]  # an order and a price, and the new price


class Core:
    """It knows how to ask. It does not know a single attachment by name."""

    def __init__(self, folder: Path) -> None:
        self.attachments = {
            file.stem: load(file) for file in sorted(folder.glob("*.py"))
        }
        self.switched_off: dict[str, str] = {}

    def price(self, order: Order) -> int:
        cents = 325 + round(95 * order.km)
        for name, change in self.attachments.items():
            if name in self.switched_off:
                continue
            try:
                cents = change(order, cents)
            except Exception as error:  # noqa: BLE001  it was written by somebody else
                self.switched_off[name] = repr(error)
        return cents


def load(file: Path) -> Attachment:
    """Reads a file that nobody has mentioned anywhere, and takes its function `change`."""
    spec = spec_from_file_location(file.stem, file)
    assert spec and spec.loader
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    change: Attachment = module.change
    return change

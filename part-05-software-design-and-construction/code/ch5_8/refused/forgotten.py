"""Somebody has forgotten to plug in the bank."""

from datetime import datetime

from rides.office import Office
from rides.tools.memory_shelf import MemoryShelf

office = Office(MemoryShelf(), datetime.now)

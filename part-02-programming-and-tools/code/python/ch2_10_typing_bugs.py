"""Chapter 2.10, layer 7: mistakes that mypy finds through the stub file _ridekit.pyi.

This file is meant to fail `mypy`; it is not meant to run.
"""

import ridekit

total: str = ridekit.fare("Madrid", 10.0)
ridekit.fare("Madrid", "10 km")
ridekit.RunningStats().count = 3
ridekit.ema([1.0, 2.0], 0.5)

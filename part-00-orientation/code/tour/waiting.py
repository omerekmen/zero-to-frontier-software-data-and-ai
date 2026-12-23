"""Two clocks, one answer: how long does the service need, and how long does the phone
wait? Once the answer leaves in two pieces, and once in one piece."""

import tempfile
from pathlib import Path

import numpy as np

from service import Service, serve
from tour import ORDER, App

for name, one_piece in (("two pieces", False), ("one piece", True)):
    with tempfile.TemporaryDirectory() as folder:
        service = Service(Path(folder))
        app = App(serve(service, one_piece).server_port)
        for i in range(200):
            app.send("/rides", ORDER, f"tap-{i}")
        own = np.median([line["ms"] for line in service.log])
        wait = np.median(app.waits)
        print(f"{name:10}  service {own:5.2f} ms   phone {wait:5.2f} ms")

"""When does the browser ask for which file, and when does it arrive? With two versions."""

import csv
import statistics
from pathlib import Path

from rides_page import Page
from stage import Loaded, Stage
from web import Answer, Request

VISITS = 9
page = Page()
connections: set[int] = set()


def handler(request: Request) -> Answer:
    connections.add(request.connection)
    return page(request)


def main() -> None:
    table = []
    with Stage() as stage:
        stage.wire.change(ms=60, mbit=10)
        print("60 ms there and back, 10 Mbit/s, a page of 17 files")
        print("           first picture   everything   connections   packets")
        for name, language in (("HTTP/1.1", "http/1.1"), ("HTTP/2", "h2")):
            address = stage.open_server(handler, language)
            visits: list[tuple[float, float, list[Loaded], int, int]] = []
            for _ in range(VISITS):
                connections.clear()
                before = stage.wire.packets
                files, paint = stage.new_load(address)
                end = max(file.ends for file in files)
                packets = stage.wire.packets - before
                visits.append((end, paint, files, len(connections), packets))
            visits.sort(key=lambda visit: visit[0])
            end, _, files, number, _ = visits[VISITS // 2]  # the one in the middle
            paint = statistics.median(visit[1] for visit in visits)
            packets = round(statistics.median(visit[4] for visit in visits))
            print(f"{name:10}{paint:11.0f} ms{end:10.0f} ms{number:14}{packets:10}")
            table += [(name, *file) for file in files]
    with Path("waterfall.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["version", *Loaded._fields])
        writer.writerows(table)


if __name__ == "__main__":
    main()

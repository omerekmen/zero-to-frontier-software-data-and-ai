"""Reads zone files and complains, before the whole world reads them."""

import sys
from pathlib import Path

from messages import Kind, kind_name
from name_server import is_under
from zones import Zone, load


def complaints(zone: Zone) -> list[str]:
    found = []
    if len(zone.get(zone.name, Kind.NS)) < 2:
        found.append("only one name server: if it fails, all your names are gone")
    for name, kinds in zone.records.items():
        if Kind.CNAME in kinds and len(kinds) > 1:
            found.append(f"{name} is an alias, so it must not have other records")
        for kind in kinds.keys() & {Kind.CNAME, Kind.NS, Kind.MX}:
            for record in kinds[kind]:
                target = record.value.split()[-1]
                about = f"{name} {kind_name(kind)} {target}"
                if zone.name * 2 in target:
                    found.append(f"{about}: is there a dot missing at the end?")
                elif is_under(target, zone.name) and target not in zone.records:
                    found.append(f"{about}: this name does not exist")
                elif kind != Kind.CNAME and zone.get(target, Kind.CNAME):
                    found.append(f"{about}: this is an alias, and not a computer")
    return found


if __name__ == "__main__":
    for file in sys.argv[1:]:
        found = complaints(load(Path(file)))
        print(f"{file}, complaints: {len(found)}")
        for complaint in found:
            print("   ", complaint)

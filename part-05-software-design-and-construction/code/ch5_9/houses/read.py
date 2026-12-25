"""What do real programs start? One row for everything that keeps running."""

import csv
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml

# Databases, queues, proxies and other tools that somebody else has made, even if the project
# has packed them anew.
OTHERS = re.compile(
    r"postgres(?!-meta)|redis|valkey|kafka|clickhouse|rabbitmq|minio|silo|seaweed|mariadb"
    r"|nginx|envoy|postgrest|imgproxy|memcached|pgbouncer|smtp"
)
# These run once at the beginning, or only for people who change the program.
ONCE = {
    "erpnext": {"configurator", "create-site"},
    "plane": {"migrator"},
    "superset": {"superset-init", "superset-node", "superset-tests-worker"},
    "boutique": {"loadgenerator"},  # it plays the customers
}
# One image for one program. Here, the names do not show it.
SAME = {"sentry-cleanup-self-hosted-local": "sentry-self-hosted-local"}


def containers(file: Path) -> Iterator[tuple[str, str]]:
    """The name of everything that is started, and where it comes from."""
    pages = [page for page in yaml.safe_load_all(file.read_text()) if page]
    if "services" not in pages[0]:  # for Kubernetes
        for page in pages:
            if page["kind"] == "Deployment":
                pod = page["spec"]["template"]["spec"]["containers"][0]
                yield page["metadata"]["name"], origin(pod)
        return
    for name, service in pages[0]["services"].items():
        yield name, origin(service)


def origin(service: dict[str, Any]) -> str:
    """The image without its version, or the file from which it is built."""
    if image := service.get("image"):
        return re.sub(r"@.*|:\$\{.*|:[^/{}]*$", "", str(image)).split("/")[-1]
    build = service["build"]
    if isinstance(build, str):
        return build.removeprefix("./")
    file = f"{build['context']}/{build.get('dockerfile', 'Dockerfile')}"
    return re.sub(r"^(\./)+", "", file)


def main(folder: str, table: str) -> None:
    with open(table, "w", newline="") as file:
        rows = csv.writer(file, lineterminator="\n")
        rows.writerow(["project", "name", "whose", "program"])
        for path in sorted(Path(folder).glob("*.yml")):
            for name, source in containers(path):
                if name in ONCE.get(path.stem, set()):
                    continue
                whose = "others" if OTHERS.search(f"{name} {source}") else "own"
                rows.writerow([path.stem, name, whose, SAME.get(source, source)])


if __name__ == "__main__":
    main(*sys.argv[1:])

"""Look at a package before you add it. (file: look.py)

python look.py pypi numpy
python look.py crates serde
python look.py npm vite
"""

import json
import re
import sys
from datetime import UTC, datetime
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ADDRESSES = {
    "pypi": "https://pypi.org/pypi/{}/json",
    "crates": "https://crates.io/api/v1/crates/{}",
    "npm": "https://registry.npmjs.org/{}",
}


def read(registry: str, name: str) -> tuple[dict[str, str], dict[str, Any]]:
    """The versions with their dates, and what else the registry knows."""
    address = ADDRESSES[registry].format(name)
    request = Request(address, headers={"User-Agent": "look.py"})
    with urlopen(request, timeout=30) as reply:
        page = json.load(reply)
    if registry == "pypi":
        files = {v: f for v, f in page["releases"].items() if f}
        dates = {v: f[0]["upload_time_iso_8601"] for v, f in files.items()}
        links = (page["info"]["project_urls"] or {}).values()
        code = min((x for x in links if "github.com" in x), key=len, default=None)
        problems = ", ".join(p["id"] for p in page["vulnerabilities"])
        return dates, {"code": code, "known problems": problems or "none"}
    if registry == "crates":
        dates = {v["num"]: v["created_at"] for v in page["versions"]}
        code, users = (page["crate"][k] for k in ("repository", "recent_downloads"))
        return dates, {"code": code, "downloads in 90 days": f"{users:,}"}
    dates = {v: page["time"][v] for v in page["versions"]}
    return dates, {"code": page.get("repository", {}).get("url")}


def age(moment: str) -> str:
    gone = datetime.now(UTC) - datetime.fromisoformat(moment)
    days = gone.total_seconds() / 86400
    if days < 2:
        return f"{24 * days:.1f} hours"
    return f"{days:.0f} days" if days < 365 else f"{days / 365:.0f} years"


def main() -> None:
    registry, name = sys.argv[1:]
    try:
        dates, facts = read(registry, name)
    except HTTPError as error:
        sys.exit(f"{registry} gives no page for {name}: error {error.code}")
    # leave out trial versions such as 2.0.0-rc.1
    dates = {v: d for v, d in dates.items() if re.fullmatch(r"[\d.]+", v)} or dates
    first, last = min(dates, key=dates.__getitem__), max(dates, key=dates.__getitem__)
    print(f"{name} on {registry}: {len(dates)} versions")
    print(f"  first release, {first}, is {age(dates[first])} old")
    print(f"  last release, {last}, is {age(dates[last])} old")
    for fact, value in facts.items():
        print(f"  {fact}: {value}")


if __name__ == "__main__":
    main()

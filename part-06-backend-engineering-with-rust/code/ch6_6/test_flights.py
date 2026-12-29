"""How often may a page fly? This is a promise, too, and one can test it."""

from time import sleep

from homes import houses, opened, shelves
from shelf import HERE
from stacks import talking


def test_a_page_with_ten_things_costs_as_much_as_one_with_one_thing() -> None:
    tower = str(houses.build(HERE / "rides") / "tower")
    with shelves() as new:
        shelf = new()
        name, folder = shelf.rpartition("/shelf_")[2][:1], shelf.partition("host=")[2]
        with talking([tower, folder, "0"]) as count:
            far = f"postgres://rides@127.0.0.1:{count('')}/shelf_{name}"
            with opened(far) as house:

                def flights(limit: int) -> int:
                    for _ in range(12):  # every line learns our question once
                        house.ask(f"GET /v1/things?limit={limit}")
                    sleep(0.1)
                    count("now")
                    page = house.ask(f"GET /v1/things?limit={limit}").json()
                    assert len(page["things"]) == limit
                    sleep(0.1)
                    return int(count("now").split()[1])

                # who is asking, and what is his: two questions, and sqlx pings twice for each
                assert flights(1) == flights(10) == 2 * 3

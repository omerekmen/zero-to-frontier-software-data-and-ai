import random
import tempfile
from pathlib import Path

import pytest

import arrows
import exercises
import forgotten
import lab
import small
import together
from cut import GENERAL, SPECIAL, in_order, without
from exam import phones, second_try
from exam.questions import QUESTIONS
from exam.shelves import FIRST_TRY, SECOND_TRY, exam
from family import MuseumSeat, SeatMuseum, classes_for, museum, price, seat
from one_for_all import letter
from pages import main as pages_main
from parts import main as parts_main
from parts.month import statement
from parts.ride import Ride
from parts.tax import tax_in
from wait import average_cost, worth_it
from wallet import Guest, Wallet, ask_the_guest, reach_into_the_pocket
from wallet import Ride as WalletRide


def random_orders(dice: random.Random) -> list[list[str]]:
    guests = ["ana@example.test", "museum@example.test", "+351911111111"]
    drivers = ["ben@rides.test", "rosa@rides.test"]
    orders = []
    for number in range(1, dice.randint(2, 30)):
        kind = dice.choice(["city", "airport"])
        km = str(dice.randint(1, 40))
        words = [str(number), dice.choice(guests), dice.choice(drivers), kind, km]
        orders.append(["receipt", *words])
    orders += [["month", guest] for guest in guests]
    orders += [["driver", driver] for driver in drivers]
    return [*orders, ["office"]]


@pytest.mark.parametrize("seed", range(100))
def test_pages_and_parts_write_the_same_letters(seed: int) -> None:
    texts = []
    for design in (pages_main, parts_main):
        with tempfile.TemporaryDirectory() as name:
            for order in random_orders(random.Random(seed)):
                design.main(Path(name), *order)
            texts.append((Path(name) / "post.txt").read_text())
    assert texts[0] == texts[1]


@pytest.mark.parametrize("wish", [None, *lab.WISHES])
def test_both_designs_grant_the_same_wish(wish: str | None) -> None:
    pages, _ = lab.try_out("pages", wish)
    parts, _ = lab.try_out("parts", wish)
    assert pages == parts


def test_the_wishes_have_come_true() -> None:
    def text(wish: str, file: str = "post.txt") -> str:
        return lab.try_out("parts", wish)[0][file]

    assert "9.90 euros, 0.47 of it tax" in text("tax")
    assert "+351911111111: Your ride: 20.00" in text("sms", "sms.txt")
    assert "+351" not in text("sms")
    assert "Tax of this month: 2.04 euros" in text("database")
    assert "Your ride: 2.20 euros" in text("bikes")
    assert "With your tip: 11.90 euros" in text("tips")


def test_old_and_new_files() -> None:
    rows = {wish: lab.try_out("parts", wish)[1] for wish in lab.WISHES}
    old = {wish: sum(not file.new for file in files) for wish, files in rows.items()}
    assert old == {"tax": 1, "sms": 1, "database": 1, "bikes": 1, "tips": 6}


def test_a_forgotten_page_costs_money() -> None:
    right = forgotten.play()
    for place, page in enumerate(forgotten.OLD):
        wrong = forgotten.play(page)
        assert wrong[place] != right[place]
        assert wrong[:place] + wrong[place + 1 :] == right[:place] + right[place + 1 :]


@pytest.mark.parametrize("name", FIRST_TRY)
def test_nobody_passes_at_first_and_everybody_in_the_end(name: str) -> None:
    assert not all(exam(FIRST_TRY[name]))
    assert exam(SECOND_TRY[name]) == [True] * len(QUESTIONS)


def test_moving_is_a_loop(tmp_path: Path) -> None:
    old = second_try.TextShelf(tmp_path / "rides.txt")
    new = second_try.DatabaseShelf(tmp_path / "rides.db")
    for number in (3, 1, 2):
        old.add(Ride(number, "ana", "ben", 990))
    for ride in old.rides():
        new.add(ride)
    assert new.rides() == old.rides()


def test_only_the_patient_sms_keeps_the_end() -> None:
    cutting, patient = phones.CuttingSms(), phones.PatientSms()
    for phone in (cutting, patient):
        statement("+351911111111", phones.RideShelf(), phone)
    assert "Together" not in "".join(cutting.screen)
    assert "".join(patient.screen).endswith("Together: 107.40 euros, 6.08 of it tax.")
    with pytest.raises(ValueError, match="160"):
        statement("+351911111111", phones.RideShelf(), phones.RefusingSms())


def test_a_stand_in_needs_only_one_button() -> None:
    notebook = small.Notebook()
    small.tax_due(small.TwoRides(), notebook)
    assert notebook.sent == [("tax@state.test", "Tax of this month: 1.80 euros.")]


def test_the_guest_knows_his_vouchers() -> None:
    def ride() -> WalletRide:
        return WalletRide(Guest(Wallet(cents=300, vouchers=[1000])), price=990)

    assert not reach_into_the_pocket(ride())
    assert ask_the_guest(ride())
    assert not ask_the_guest(WalletRide(Guest(Wallet(cents=300)), price=990))


def test_the_order_is_hidden_in_the_class_line() -> None:
    assert SeatMuseum().price() == 1091
    assert MuseumSeat().price() == 1071
    assert price(990, [museum, seat]) == SeatMuseum().price()
    assert price(990, [seat, museum]) == MuseumSeat().price()
    assert [classes_for(n) for n in range(6)] == [2**n for n in range(6)]


def test_flags_make_more_ways_than_letters() -> None:
    assert letter(990) == "Your ride: 9.90 euros, 0.56 of it tax."
    assert letter(990, driver=True) == letter(990, driver=True, museum=True, sms=True)


def test_the_two_arrows_of_asyncio() -> None:
    graph = arrows.draw(arrows.folder_of("asyncio"))
    cut = without(graph, GENERAL, SPECIAL)
    assert len(arrows.largest_circle(graph)) == 14
    assert len(arrows.largest_circle(cut)) == 2
    assert arrows.average_reach(graph) > 0.5
    assert arrows.average_reach(cut) < 0.3
    assert sorted(in_order(cut)) == sorted(graph)


def test_without_circles_half_is_the_limit() -> None:
    dice = random.Random(1)
    for modules in range(1, 30):
        limit = (modules + 1) / (2 * modules)
        full = exercises.longest_way(modules)
        assert arrows.average_reach(full) == pytest.approx(limit)
        some = {a: {b for b in full[a] if dice.random() < 0.3} for a in full}
        assert arrows.average_reach(some) <= limit
        assert len(arrows.largest_circle(some)) == 1
        circle = full | {"0": {str(modules - 1)} - {"0"}}
        assert arrows.average_reach(circle) == 1


def test_direct_arrows_come_first() -> None:
    graph = together.short_names(arrows.draw(arrows.folder_of("_pytest")))
    found = together.pairs(graph, together.changes())
    near = [pair for pair in found if pair.steps == 1]
    far = [pair for pair in found if pair.steps != 1]
    assert sum(p.both for p in near) / sum(p.chance for p in near) > 1.3
    assert sum(p.both for p in far) / sum(p.chance for p in far) < 0.85
    names = {pair.names: pair for pair in found}
    assert names["hookspec", "warnings"].steps == 2


def test_waiting() -> None:
    assert worth_it(later=3) == pytest.approx(1 / 3)
    assert average_cost(1 / 3, 3, random.Random(3)) == pytest.approx(1, abs=0.05)


def test_answers() -> None:
    assert price(990, [exercises.night, seat, museum]) == 1293
    assert exercises.who_notices("parts", "parts.tax") == [
        "parts.drivers",
        "parts.main",
        "parts.month",
        "parts.office",
        "parts.receipt",
        "parts.tax",
    ]
    assert tax_in(1060) == 60

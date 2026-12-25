//! The office with a shelf in the memory and a bank made of paper.

use model::{booking::RequestId, driving::DriverId, money::Money};
use office::{No, Office};
use outside::{MemoryShelf, PaperBank, console};

const ANA: RequestId = RequestId(1);
const BEN: DriverId = DriverId(8);

type Paper<C> = Office<MemoryShelf, PaperBank, C>;

/// Ana has asked for a car, and Ben has accepted.
fn ben_is_on_his_way() -> Paper<impl Fn() -> u32> {
    let (shelf, bank) = (MemoryShelf::default(), PaperBank::default());
    let mut office = Office {
        shelf,
        bank,
        now: || 0,
    };
    office.ask("ana", 42, false).unwrap();
    office.accept(ANA, BEN, 9).unwrap();
    office
}

#[test]
fn if_the_car_says_no_nothing_has_happened() {
    let mut office = ben_is_on_his_way();
    let (dana, _) = office.ask("dana", 30, false).unwrap();
    let no = office.accept(RequestId(dana), BEN, 9).unwrap_err();
    assert_eq!(
        no,
        No::NotPossible("somebody does not want to share the car")
    );
    office.accept(RequestId(dana), DriverId(17), 9).unwrap();
}

#[test]
fn whoever_asks_twice_pays_once() {
    let mut office = ben_is_on_his_way();
    office.get_in(ANA).unwrap();
    assert_eq!(office.get_out(ANA), Ok(Money::euros(724)));
    assert_eq!(office.get_out(ANA), Ok(Money::euros(724)));
    assert_eq!(office.bank.paid.len(), 1);
}

#[test]
fn if_the_bank_says_no_the_bill_stays_open() {
    let mut office = ben_is_on_his_way();
    office.bank.without_money.push("ana".to_owned());
    office.get_in(ANA).unwrap();
    office.get_out(ANA).unwrap();
    assert!(office.bank.paid.is_empty());
    assert!(office.shelf.kept.bills.get_mut(&1).unwrap().pay(0).is_ok());
}

#[test]
fn a_door_finds_words_for_every_no() {
    let mut office = ben_is_on_his_way();
    for (line, answer) in [
        ("cancel 7", "nobody knows request 7"),
        ("get_out 1", "no: this guest is not in the car"),
        ("cancel 1", "this costs 0.00 EUR"),
        ("ask ana far", "?"),
        ("sing", "?"),
    ] {
        assert_eq!(console::answer(&mut office, line), answer);
    }
}

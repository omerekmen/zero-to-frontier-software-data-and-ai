//! The night program in Rust. For all 330 nights, it must say the same as the old one.

mod record;

pub use record::{Night, nights};
use std::collections::BTreeMap;
use std::fmt::Write;

const RUI: &str = "17"; // He lent us his car in the first week.
const BUSY_DAY: u32 = 10;
const EXTRA: i64 = 500;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Paid {
    Card,
    Cash,
}

#[derive(Clone, Copy, Debug)]
pub struct Ride<'a> {
    pub driver: &'a str,
    pub paid: Paid,
    pub cents: i64,
}

/// Only cards and cash. Marta pays the vouchers by hand.
///
/// # Panics
///
/// If the price of such a ride is not a number, as the old program did.
#[must_use]
pub fn read(line: &str) -> Option<Ride<'_>> {
    let [driver, paid, cents] = line.trim().split(';').collect::<Vec<_>>()[..] else {
        return None;
    };
    let paid = match paid {
        "card" => Paid::Card,
        "cash" => Paid::Cash,
        _ => return None,
    };
    let cents = cents.parse().expect("this ride has no price");
    Some(Ride {
        driver,
        paid,
        cents,
    })
}

fn fee(driver: &str, cents: i64) -> i64 {
    if driver == RUI { 0 } else { cents * 20 / 100 }
}

/// What every driver gets. A number below zero is what he owes us.
pub fn settle<'a>(rides: impl Iterator<Item = Ride<'a>>, sunday: bool) -> BTreeMap<&'a str, i64> {
    let mut accounts: BTreeMap<&str, (i64, u32)> = BTreeMap::new();
    for ride in rides {
        let (money, count) = accounts.entry(ride.driver).or_default();
        *count += 1;
        *money += match ride.paid {
            Paid::Card => ride.cents - fee(ride.driver, ride.cents),
            Paid::Cash => -fee(ride.driver, ride.cents),
        };
    }
    let finish = |(driver, (mut money, count))| {
        if count >= BUSY_DAY {
            money += EXTRA;
        }
        if sunday {
            money += money * 10 / 100;
        }
        (driver, money)
    };
    accounts.into_iter().map(finish).collect()
}

/// The texts of the two files, `bank.txt` and `debts.txt`.
#[must_use]
pub fn answer(rides: &str, sunday: bool) -> (String, String) {
    let (mut bank, mut debts, mut sum) = (String::new(), String::new(), 0);
    for (driver, money) in settle(rides.lines().filter_map(read), sunday) {
        if money > 0 {
            let _ = writeln!(bank, "{driver};{money}");
            sum += money;
        }
        if money < 0 {
            let _ = writeln!(debts, "{driver};{}", -money);
        }
    }
    let _ = writeln!(bank, "SUM;{sum}");
    (bank, debts)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn all_nights_are_the_same() {
        for night in nights() {
            let (bank, debts) = answer(night.rides, night.sunday);
            assert_eq!((bank.as_str(), debts.as_str()), (night.bank, night.debts));
        }
    }

    #[test]
    fn a_voucher_needs_no_price() {
        assert!(read("8;voucher;").is_none());
    }

    #[test]
    fn a_division_is_cut_towards_zero() {
        assert_eq!(-15 / 10, -1); // in Python, -15 // 10 is -2
    }
}

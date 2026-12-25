//! Reads the same two files that the Python tests read.

const NOVEMBER: &str = include_str!("../../november.txt");
const INVENTED: &str = include_str!("../../invented.txt");

pub struct Night<'a> {
    pub sunday: bool,
    pub rides: &'a str,
    pub bank: &'a str,
    pub debts: &'a str,
}

/// `2026-11-01` was a Sunday, and all our nights are in this November.
fn is_sunday(day: &str) -> bool {
    let number: u32 = day.strip_prefix("2026-11-").unwrap().parse().unwrap();
    number % 7 == 1
}

fn night(part: &'static str) -> Night<'static> {
    let (day, rest) = part.split_once('\n').unwrap();
    let (rides, rest) = rest.split_once("-- bank.txt\n").unwrap();
    let (bank, debts) = rest.split_once("-- debts.txt\n").unwrap();
    let sunday = is_sunday(day);
    Night {
        sunday,
        rides,
        bank,
        debts,
    }
}

pub fn nights() -> impl Iterator<Item = Night<'static>> {
    let parts = NOVEMBER.split("== ").skip(1);
    parts.chain(INVENTED.split("== ").skip(1)).map(night)
}

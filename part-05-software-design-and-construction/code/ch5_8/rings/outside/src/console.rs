//! A door for whoever sits at the keyboard. One line in, one line out.

use std::collections::BTreeMap;

use model::{billing::Reason, booking::RequestId, driving::DriverId, money::Money};
use office::{No, Office, needs::Boxes};

use crate::{MemoryShelf, PaperBank};

pub fn answer<C: Fn() -> u32>(
    office: &mut Office<MemoryShelf, PaperBank, C>,
    line: &str,
) -> String {
    let words: Vec<&str> = line.split_whitespace().collect();
    act(office, &words).unwrap_or_else(|no| match no {
        No::Unknown(RequestId(number)) => format!("nobody knows request {number}"),
        No::NotPossible(why) => format!("no: {why}"),
    })
}

fn act<C: Fn() -> u32>(
    office: &mut Office<MemoryShelf, PaperBank, C>,
    words: &[&str],
) -> Result<String, No> {
    let numbers: Vec<u32> = words.iter().filter_map(|word| word.parse().ok()).collect();
    Ok(match (words, &numbers[..]) {
        (["ask", guest, km, shared @ ..], _) => {
            let Some(tenths) = tenths(km) else {
                return Ok("?".to_owned());
            };
            let (number, price) = office.ask(guest, tenths, !shared.is_empty())?;
            format!("request {number} costs {price}")
        }
        (["accept", ..], &[number, driver, minutes]) => {
            office.accept(RequestId(number), DriverId(driver), minutes)?;
            format!("driver {driver} is on his way")
        }
        (["get_in", _], &[number]) => {
            office.get_in(RequestId(number))?;
            "the guest sits in the car".to_owned()
        }
        (["get_out", _], &[number]) => {
            format!("the guest pays {}", office.get_out(RequestId(number))?)
        }
        (["cancel", _], &[number]) => format!("this costs {}", office.cancel(RequestId(number))?),
        (["board"], _) => board(&office.shelf.kept),
        _ => "?".to_owned(),
    })
}

/// "4.2" kilometres are 42 tenths.
fn tenths(km: &str) -> Option<u64> {
    let (whole, tenth) = km.split_once('.').unwrap_or((km, "0"));
    Some(10 * whole.parse::<u64>().ok()? + tenth.parse::<u64>().ok().filter(|&tenth| tenth < 10)?)
}

fn board(boxes: &Boxes) -> String {
    let mut lines: BTreeMap<u32, (u32, u64)> = BTreeMap::new();
    for (number, bill) in &boxes.bills {
        let driver = boxes.requests[number].driver();
        if let (Some(DriverId(driver)), Reason::Trip) = (driver, bill.reason()) {
            let line = lines.entry(driver).or_default();
            *line = (line.0 + 1, line.1 + bill.amount().cents());
        }
    }
    let texts: Vec<String> = lines
        .iter()
        .map(|(driver, (guests, cents))| {
            format!("driver {driver}: {guests} guest, {}", Money::euros(*cents))
        })
        .collect();
    texts.join("; ")
}

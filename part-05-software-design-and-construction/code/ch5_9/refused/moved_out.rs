//! The person with the prices has moved out. Who has to know this?
use std::convert::Infallible;

#[derive(Debug)]
struct NoAnswer;

fn near(tenths: u64) -> Result<u64, Infallible> {
    Ok(325 + (95 * tenths + 5) / 10)
}

fn far(tenths: u64) -> Result<u64, NoAnswer> {
    if tenths < 1000 {
        near(tenths).map_err(|_| NoAnswer)
    } else {
        Err(NoAnswer)
    }
}

fn main() {
    let Ok(before) = near(42);
    println!("{before}");
    let Ok(after) = far(42);
    println!("{after}");
}

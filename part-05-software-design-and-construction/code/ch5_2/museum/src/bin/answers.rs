//! Exercise 14: the old program in Rust reads a ride of seven kilometres, written as 7.0.

use museum::old::calc;

const NOVEMBER: &str = include_str!("../../../november.csv");

fn main() {
    let ride = "ordered_at,kind,km,end,seconds\n2026-11-20 12:00,city,7.0,done,\n";
    print!("{}", calc(ride));
    println!("the whole month: {}", calc(NOVEMBER).lines().last().unwrap());
}

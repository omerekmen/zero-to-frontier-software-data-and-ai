//! Chapter 2.7: plain integer overflow behaves differently in debug and release builds.

fn main() {
    // Read the number at run time so the compiler cannot see the overflow coming
    let n: u8 = std::env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(250);
    let sum = n + 10;
    println!("{n} + 10 = {sum}");
}

//! Two small functions, to see what the compiler makes of them (listing.sh).

#[unsafe(no_mangle)]
pub fn fare(km: u64) -> u64 {
    325 + 95 * km
}

#[unsafe(no_mangle)]
pub fn sum_to_100() -> u64 {
    let mut sum = 0;
    for i in 1..=100 {
        sum += i;
    }
    sum
}

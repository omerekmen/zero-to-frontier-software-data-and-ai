//! Chapter 2.7: a first Rust program: values, types, functions and control flow.

use ch2_7::stats::{mean, std_dev};

/// A function: parameter and return types are always written out.
fn fare(base: f64, per_km: f64, km: f64) -> f64 {
    base + per_km * km // the last expression, without a semicolon, is the return value
}

fn main() {
    // 1. Variables are immutable unless declared `mut`; types are inferred or written
    let city = "Madrid"; // &str, a borrowed string slice
    let km: f64 = 2.5;
    let mut rides = 0; // i32 unless told otherwise
    rides += 1;
    println!(
        "1. {city}: {rides} ride of {km} km costs {:.2} euros",
        fare(3.5, 1.4, km)
    );

    // 2. Shadowing: a new variable with the same name, possibly a new type
    let km = km.round() as i64;
    println!("2. km rounded and converted to an integer: {km}");

    // 3. Control flow: if is an expression; match must cover every case
    let size = if km < 3 { "short" } else { "long" };
    let label = match km {
        0 => "none",
        1..=2 => "one or two",
        _ => "more",
    };
    println!("3. a {size} ride: {label}");

    // 4. A vector, a loop, and an iterator doing the same sum
    let fares = vec![4.14, 4.65, 5.69, 5.19, 5.06];
    let mut total = 0.0;
    for f in &fares {
        total += f;
    }
    let total_iter: f64 = fares.iter().sum();
    println!("4. total {total:.2} (loop) = {total_iter:.2} (iterator)");

    // 5. Functions that can fail to have an answer return Option
    println!(
        "5. mean {:?}, std {:?}, mean of nothing {:?}",
        mean(&fares),
        std_dev(&fares).map(|s| (s * 1000.0).round() / 1000.0),
        mean(&[])
    );

    // 6. Integer overflow: say what you want explicitly
    let big: u8 = 250;
    println!(
        "6. 250u8 + 10: checked {:?}, wrapping {}, saturating {}",
        big.checked_add(10),
        big.wrapping_add(10),
        big.saturating_add(10)
    );
}

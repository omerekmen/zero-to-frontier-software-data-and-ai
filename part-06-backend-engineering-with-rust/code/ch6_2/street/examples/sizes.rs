//! What does somebody hold while he sleeps? The compiler knows it to the byte.
//!
//!     cargo run --release --example sizes

use std::hint::black_box;
use std::mem::{size_of, size_of_val};
use std::time::Duration;
use street::by_hand::{Bring, bring};
use street::{Nap, nap};

const A_WHILE: Duration = Duration::from_millis(250);

/// Only sleeps.
async fn sleeps() {
    nap(A_WHILE).await;
}

/// Reads a letter, sleeps, and looks at the letter again.
async fn holds_the_letter() -> usize {
    let letter = black_box([b'a'; 8_192]);
    nap(A_WHILE).await;
    letter.len()
}

/// Reads a letter, and keeps only what it needs. The letter is gone before it goes to bed.
async fn holds_a_number() -> usize {
    let length = {
        let letter = black_box([b'a'; 8_192]);
        letter.len()
    };
    nap(A_WHILE).await;
    length
}

/// The letter lies in a cupboard, and he holds only the key.
async fn holds_a_key() -> usize {
    let letter = Box::new(black_box([b'a'; 8_192]));
    nap(A_WHILE).await;
    letter.len()
}

/// Whoever waits for somebody holds everything that this one holds.
async fn waits_for_another_one() -> usize {
    holds_the_letter().await + holds_the_letter().await
}

/// Two at the same time: now both letters lie on the table.
async fn waits_for_two() -> usize {
    let (a, b) = street::beside(holds_the_letter(), holds_the_letter()).await;
    a + b
}

fn main() {
    println!("{:46}{:>6} bytes", "a nap", size_of::<Nap>());
    println!("{:46}{:>6}", "an async fn that only sleeps", size_of_val(&sleeps()));
    println!("{:46}{:>6}", "holds a number", size_of_val(&holds_a_number()));
    println!("{:46}{:>6}", "holds a letter of 8,192 bytes", size_of_val(&holds_the_letter()));
    println!("{:46}{:>6}", "holds the key of a cupboard", size_of_val(&holds_a_key()));
    println!(
        "{:46}{:>6}",
        "waits for two letters, one after the other",
        size_of_val(&waits_for_another_one())
    );
    println!("{:46}{:>6}", "waits for two letters at the same time", size_of_val(&waits_for_two()));
    println!("{:46}{:>6}", "the same in a box of its own", size_of_val(&Box::pin(waits_for_two())));
    println!();
    println!("{:46}{:>6}", "bring, from the compiler", size_of_val(&bring(720)));
    println!("{:46}{:>6}", "bring, by hand", size_of::<Bring>());
}

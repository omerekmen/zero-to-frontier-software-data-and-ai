//! How quickly does our crate close letters, and how long does it look at a secret?

use seal::{Key, Receiver, Sender, same};
use std::hint::black_box;
use std::time::Instant;

/// The shortest of 20 attempts, because all others were disturbed by something.
fn nanoseconds(rounds: u32, mut work: impl FnMut()) -> f64 {
    let attempts = (0..20).map(|_| {
        let start = Instant::now();
        for _ in 0..rounds {
            work();
        }
        start.elapsed().as_nanos() as f64 / f64::from(rounds)
    });
    attempts.fold(f64::INFINITY, f64::min)
}

fn main() {
    for size in [100, 16_384] {
        let text = vec![7; size];
        let mut sender = Sender::new(Key::new([1; 32]));
        let close = nanoseconds(2_000, || {
            black_box(sender.close(black_box(&text), b"head"));
        });
        let (mut sender, mut receiver) =
            (Sender::new(Key::new([2; 32])), Receiver::new(Key::new([2; 32])));
        let letters: Vec<_> =
            (0..40_000 / size.div_ceil(1_000)).map(|_| sender.close(&text, b"head")).collect();
        let mut letters = letters.iter();
        let open = nanoseconds(100, || {
            let letter = letters.next().expect("there are enough letters");
            black_box(receiver.open(letter, b"head")).expect("a good seal");
        });
        let (close, open) = (close / 1e3, open / 1e3);
        println!("{size} bytes: closed in {close:.2} µs, opened in {open:.2} µs");
    }
    // The three guesses take turns, so that a busy moment does not hit only one of them.
    let secret = [9; 32];
    let mut best = [(0, f64::INFINITY), (16, f64::INFINITY), (32, f64::INFINITY)];
    for _ in 0..20 {
        for (right, time) in &mut best {
            let guess: [u8; 32] = std::array::from_fn(|i| if i < *right { 9 } else { 8 });
            *time = time.min(nanoseconds(20_000, || {
                black_box(same(black_box(&secret), black_box(&guess)));
            }));
        }
    }
    for (right, time) in best {
        println!("a guess with {right} right bytes: compared in {time:.1} ns");
    }
}

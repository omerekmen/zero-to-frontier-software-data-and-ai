//! What does one more box cost, if the compiler knows it, and if it does not?

use patterns::boxes::{City, Plus, Price, boxed};
use std::hint::black_box;
use std::time::Instant;

const CALLS: u64 = 50_000_000;

/// The compiler writes this function once for every type of box.
fn nanoseconds<P: Price + ?Sized>(price: &P) -> f64 {
    let once = || {
        let start = Instant::now();
        let mut sum = 0;
        for _ in 0..CALLS {
            sum += price.price(black_box(5));
        }
        black_box(sum);
        start.elapsed().as_secs_f64() * 1e9 / CALLS as f64
    };
    (0..5).map(|_| once()).fold(f64::INFINITY, f64::min)
}

fn main() {
    let known = [
        nanoseconds(&City),
        nanoseconds(&Plus(City)),
        nanoseconds(&Plus(Plus(City))),
        nanoseconds(&Plus(Plus(Plus(Plus(City))))),
        nanoseconds(&Plus(Plus(Plus(Plus(Plus(Plus(Plus(Plus(City))))))))),
    ];
    let unknown = [0, 1, 2, 4, 8].map(|boxes| nanoseconds(black_box(boxed(boxes)).as_ref()));
    let line = |times: [f64; 5]| times.map(|time| format!("{time:8.2}")).concat();
    println!("boxes                 0       1       2       4       8");
    println!("Rust, Plus<P>  {}  nanoseconds", line(known));
    println!("Rust, dyn      {}  nanoseconds", line(unknown));
}

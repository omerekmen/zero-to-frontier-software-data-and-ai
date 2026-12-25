//! What does a border cost? One small question, asked in three ways.

use std::{hint::black_box, io, net::TcpListener, thread, time::Instant};

use village::{Far, Near, NoAnswer, Prices, open_house};

/// The middle one of 101 rounds, in nanoseconds for each question.
fn nanoseconds(
    times: u32,
    mut ask: impl FnMut() -> Result<u64, NoAnswer>,
) -> Result<f64, NoAnswer> {
    let mut rounds = Vec::new();
    for _ in 0..101 {
        let start = Instant::now();
        for _ in 0..times {
            black_box(ask()?);
        }
        rounds.push(start.elapsed().as_secs_f64() * 1e9 / f64::from(times));
    }
    rounds.sort_by(f64::total_cmp);
    Ok(rounds[50])
}

fn main() -> Result<(), NoAnswer> {
    let door = TcpListener::bind("127.0.0.1:0")?;
    let address = door.local_addr()?;
    let house: thread::JoinHandle<io::Result<()>> =
        thread::spawn(move || open_house(&door, 1 + 101 * 20));

    let near = nanoseconds(1_000_000, || {
        let Ok(cents) = Near.price(black_box(42));
        Ok(cents)
    })?;
    let mut far = Far::call(address)?;
    let open_line = nanoseconds(200, || far.price(black_box(42)))?;
    drop(far);
    let new_line = nanoseconds(20, || Far::call(address)?.price(black_box(42)))?;
    println!("over the shoulder   {near:12.1} ns");
    println!("over an open line   {open_line:12.0} ns");
    println!("a new line each time{new_line:12.0} ns");
    house.join().expect("the house is well")?;
    Ok(())
}

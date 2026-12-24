//! Many silent visitors, and a few who ask without a break.
//! Usage: crowd PORT SILENT TALKING SECONDS. Prints "ready" when the silent ones are there,
//! and later the number of answers per second.

use server::visitor::Visitor;
use std::io;
use std::net::TcpStream;
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::thread;
use std::time::Duration;

fn main() -> io::Result<()> {
    let numbers: Vec<u16> = std::env::args().skip(1).map_while(|word| word.parse().ok()).collect();
    let &[port, silent, talking, seconds] = &numbers[..] else {
        panic!("Usage: crowd PORT SILENT TALKING SECONDS")
    };
    let mut crowd = Vec::new();
    for number in 1..=silent {
        crowd.push(TcpStream::connect(("127.0.0.1", port))?);
        if number % 50 == 0 {
            thread::sleep(Duration::from_millis(2)); // the queue in front of the door is short
        }
    }
    println!("ready");
    thread::sleep(Duration::from_secs(1));
    let answers = Arc::new(AtomicUsize::new(0));
    for _ in 0..talking {
        let answers = Arc::clone(&answers);
        thread::spawn(move || {
            let mut visitor = Visitor::new(port).expect("the door is open");
            loop {
                match visitor.ask("/price?city=Lisbon&km=6.4") {
                    Ok((200, b"9.33\n")) => answers.fetch_add(1, Relaxed),
                    answer => panic!("this is not our answer: {answer:?}"),
                };
            }
        });
    }
    thread::sleep(Duration::from_secs(seconds.into()));
    println!("{}", answers.load(Relaxed) / usize::from(seconds));
    drop(crowd);
    Ok(())
}

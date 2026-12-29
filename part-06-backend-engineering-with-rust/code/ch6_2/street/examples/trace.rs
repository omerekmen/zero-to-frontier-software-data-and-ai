//! Ana taps, and João taps 10 milliseconds later. Who is looked at, and when?
//!
//!     cargo run --release --example trace

use std::cell::RefCell;
use std::pin::Pin;
use std::task::{Context, Poll};
use std::time::{Duration, Instant};
use street::{Sleeper, beside, everybody, nap};

fn ms(ms: u64) -> Duration {
    Duration::from_millis(ms)
}

/// One look: when, how long, at whom, and what did he say?
struct Look {
    at: Duration,
    took: Duration,
    who: &'static str,
    ready: bool,
}

/// Looks over somebody's shoulder, and writes down every time that he is looked at.
struct Watched<'a> {
    who: &'static str,
    work: Sleeper<'a>,
    begin: Instant,
    looks: &'a RefCell<Vec<Look>>,
}

impl Future for Watched<'_> {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, context: &mut Context<'_>) -> Poll<()> {
        let at = self.begin.elapsed();
        let result = self.work.as_mut().poll(context);
        let (took, ready) = (self.begin.elapsed() - at, result.is_ready());
        self.looks.borrow_mut().push(Look { at, took, who: self.who, ready });
        result
    }
}

/// The bank and the couriers are asked at the same time. Then it is stored.
async fn tap(comes_after: Duration) {
    nap(comes_after).await;
    beside(nap(ms(250)), nap(ms(90))).await;
    nap(ms(3)).await;
}

fn main() {
    let (begin, looks) = (Instant::now(), RefCell::new(vec![]));
    let one = |who, after| -> Sleeper {
        let work = Box::pin(tap(ms(after)));
        Box::pin(Watched { who, work, begin, looks: &looks })
    };
    everybody(vec![one("Ana", 0), one("João", 10)]);
    let all = begin.elapsed();
    let looks = looks.into_inner();
    for Look { at, who, ready, .. } in &looks {
        let says = if *ready { "Ready" } else { "Pending" };
        println!("{:4} ms  {who:5} {says}", at.as_millis());
    }
    let work: Duration = looks.iter().map(|look| look.took).sum();
    println!(
        "\n{} looks in {} ms, and together they took {} µs",
        looks.len(),
        all.as_millis(),
        work.as_micros()
    );
}

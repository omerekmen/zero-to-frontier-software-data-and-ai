//! Visitors who come when they want, whether the server is ready for them or not.

use crate::evented;
use crate::talk::{Handler, Question, Reply};
use crate::visitor::Visitor;
use std::net::TcpListener;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::thread::{self, sleep};
use std::time::{Duration, Instant};
use threads::pool::Pool;

/// When somebody asked, and how long the answer took.
pub type Wait = (Duration, Duration);

/// Random numbers. The same beginning always gives the same row.
pub struct Dice(pub u64);

impl Dice {
    /// A random time with this average. Short ones are frequent, and long ones are rare.
    pub fn time(&mut self, average: Duration) -> Duration {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut number = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        number = (number ^ (number >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        let part = ((number ^ (number >> 31)) >> 11) as f64 / (1_u64 << 53) as f64;
        average.mul_f64(-(1.0 - part).ln())
    }
}

/// A server with four threads for the work. Returns its port.
pub fn open(work: impl Fn() + Send + Sync + 'static) -> u16 {
    let door = TcpListener::bind("127.0.0.1:0").expect("a free port");
    let port = door.local_addr().expect("the door has an address").port();
    let handler: Arc<Handler> = Arc::new(move |_: &Question| {
        work();
        Reply::text(200, "9.33\n")
    });
    thread::spawn(move || evented::all(door, handler, Some(Pool::new(4, 100_000))));
    port
}

/// Somebody asks at each of these moments. Returns every moment, and how long it took from
/// then until the answer was here.
/// There must be more visitors than can wait at the same time. But if there are too many,
/// each of them is silent for so long that our server hangs up.
pub fn visit(port: u16, begin: Instant, moments: &[Duration], visitors: usize) -> Vec<Wait> {
    let (next, waits) = (AtomicUsize::new(0), Mutex::new(Vec::new()));
    thread::scope(|all| {
        for _ in 0..visitors {
            all.spawn(|| {
                let mut visitor = Visitor::new(port).expect("the door is open");
                while let Some(&moment) = moments.get(next.fetch_add(1, Relaxed)) {
                    sleep(moment.saturating_sub(begin.elapsed()));
                    visitor.ask("/").expect("an answer");
                    waits.lock().unwrap().push((moment, begin.elapsed() - moment));
                }
            });
        }
    });
    waits.into_inner().unwrap()
}

/// So many milliseconds did the visitor wait who stands at this place of a hundred.
pub fn place(waits: &mut [Wait], of_a_hundred: f64) -> f64 {
    waits.sort_unstable_by_key(|(_, wait)| *wait);
    waits[(waits.len() as f64 * of_a_hundred / 100.0) as usize].1.as_secs_f64() * 1e3
}

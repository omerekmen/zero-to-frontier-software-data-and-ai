//! The truck of chapter 6.1, line by line, but with tasks: whoever comes first drives. What
//! happens if the driver goes home in the middle of the road?
//!
//!     cargo run --release -p archive --example amateur -- FILE

use std::fs::{self, File, OpenOptions};
use std::future::poll_fn;
use std::io::Write;
use std::mem::take;
use std::pin::pin;
use std::sync::{Arc, Mutex};
use std::task::Poll;
use std::time::Duration;
use tokio::sync::Notify;
use tokio::task::{JoinSet, spawn_blocking};
use tokio::time::timeout;

#[derive(Default)]
struct Yard {
    lines: Vec<u8>,
    put: u64,
    stored: u64,
    away: bool,
}

struct Truck {
    file: Arc<File>,
    yard: Mutex<Yard>,
    back: Notify,
}

impl Truck {
    fn put(&self, line: &str) -> u64 {
        let mut yard = self.yard.lock().expect("calm");
        yard.lines.extend_from_slice(line.as_bytes());
        yard.lines.push(b'\n');
        yard.put += 1;
        yard.put
    }

    async fn wait(&self, ticket: u64) {
        loop {
            let back = self.back.notified();
            let (load, last) = {
                let mut yard = self.yard.lock().expect("calm");
                if ticket <= yard.stored {
                    return;
                }
                if yard.away {
                    (None, 0)
                } else {
                    yard.away = true;
                    (Some(take(&mut yard.lines)), yard.put)
                }
            };
            let Some(load) = load else {
                back.await;
                continue;
            };
            let road = Arc::clone(&self.file);
            let trip = move || (&*road).write_all(&load).and_then(|()| road.sync_data());
            let there = spawn_blocking(trip).await; // and if he disappears here?
            there.expect("nobody falls over").expect("the disk is fine");
            let mut yard = self.yard.lock().expect("calm");
            (yard.away, yard.stored) = (false, last);
            drop(yard);
            self.back.notify_waiters();
        }
    }
}

/// Lets somebody take one step, and then he is gone.
async fn one_step(work: impl Future) {
    let mut work = pin!(work);
    poll_fn(|context| {
        let _ = work.as_mut().poll(context);
        Poll::Ready(())
    })
    .await;
}

/// Ana taps first, and then 99 others. How many of them wait for ever?
async fn evening(path: &str, she_stays: bool) {
    let _ = fs::remove_file(path);
    let file = OpenOptions::new().create(true).append(true).open(path).expect("a new file");
    let (file, yard, back) = (Arc::new(file), Mutex::default(), Notify::new());
    let truck = Arc::new(Truck { file, yard, back });
    let ana = truck.wait(truck.put("Ana"));
    if she_stays {
        ana.await
    } else {
        one_step(ana).await
    }
    let mut others = JoinSet::new();
    for n in 1..100 {
        let truck = Arc::clone(&truck);
        others.spawn(async move {
            let ticket = truck.put(&format!("person {n}"));
            timeout(Duration::from_secs(2), truck.wait(ticket)).await.is_ok()
        });
    }
    let happy = others.join_all().await.into_iter().filter(|&happy| happy).count();
    let lines = fs::read_to_string(path).expect("our file").lines().count();
    let ana = if she_stays { "Ana stays:   " } else { "Ana hangs up:" };
    println!("{ana} {happy:2} of 99 others get a receipt, and {lines:3} lines are stored");
}

#[tokio::main]
async fn main() {
    let path = std::env::args().nth(1).expect("the name of a file");
    evening(&path, true).await;
    evening(&path, false).await;
    let _ = fs::remove_file(path);
}

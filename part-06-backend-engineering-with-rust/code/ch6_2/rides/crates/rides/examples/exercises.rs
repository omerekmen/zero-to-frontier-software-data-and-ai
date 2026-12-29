//! The programs behind some of the answers. The clock stands still, and jumps.
//!
//!     cargo run --example exercises

use city::{Bank, Couriers};
use rides::office::{No, Office};
use std::fs;
use std::pin::pin;
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::{Mutex, mpsc, oneshot};
use tokio::time::{Instant, interval, sleep, timeout};
use words::{Day, Thing};

/// Exercise 6: a letter to a neighbour, who needs a tenth of a second.
async fn ask() {
    sleep(Duration::from_millis(100)).await;
}

async fn how_long(name: &str, work: impl Future) {
    let begin = Instant::now();
    work.await;
    println!("   {name:52}{:4} ms", begin.elapsed().as_millis());
}

/// Exercise 7: the bank needs three seconds, and wishes come in at a steady pace.
async fn a_slow_bank(a_second: u32) {
    let folder = std::env::temp_dir().join(format!("exercise-{}", std::process::id()));
    let _ = fs::create_dir_all(&folder);
    let people = a_second * 10;
    let lines = |line: fn(u32) -> String| (0..people).map(line).collect::<String>();
    let write = |name: &str, text| fs::write(folder.join(name), text).expect("a folder");
    write("accounts.txt", lines(|n| format!("badge-{n} {n} 2000\n")));
    write("trips.txt", lines(|n| format!("{n} {n}\n")));
    write("day.log", lines(|n| format!("found {n} {n} 10 umbrella\n")));
    let bank = Bank::new(Duration::from_secs(3));
    let couriers = Couriers::new(Duration::from_millis(90), usize::MAX);
    let office = Arc::new(Office::open(&folder, Day(12), bank, couriers).expect("an office"));
    let (begin, mut full) = (Instant::now(), None);
    for n in 0..people {
        sleep((begin + Duration::from_secs(1) * n / a_second) - Instant::now()).await;
        if let Err(No::Full) = office.bring(&format!("badge-{n}"), Thing(n)) {
            full.get_or_insert(begin.elapsed());
        }
    }
    let says = full.map_or("never".into(), |at| format!("after {:.1} s", at.as_secs_f64()));
    println!("   {a_second:5} wishes a second: all hands are full {says}");
    let _ = fs::remove_dir_all(folder);
}

/// Exercise 9: ten seconds of patience, and a bell that rings every five. Is it ever over?
async fn patience(a_new_one_every_time: bool) -> bool {
    let mut bell = interval(Duration::from_secs(5));
    let mut one = pin!(sleep(Duration::from_secs(10)));
    let turns = async {
        loop {
            if a_new_one_every_time {
                tokio::select! {
                    () = sleep(Duration::from_secs(10)) => return,
                    _ = bell.tick() => {}
                }
            } else {
                tokio::select! {
                    () = &mut one => return,
                    _ = bell.tick() => {}
                }
            }
        }
    };
    timeout(Duration::from_secs(3_600), turns).await.is_ok()
}

/// Exercise 10: wherever somebody drops him, he goes home by himself.
struct Courier {
    name: &'static str,
    home: mpsc::UnboundedSender<&'static str>,
}

impl Drop for Courier {
    fn drop(&mut self) {
        let _ = self.home.send(self.name);
    }
}

/// His list is a letter box, too: whoever has come home lies in it.
async fn clerk(mut letters: mpsc::Receiver<oneshot::Sender<Option<Courier>>>) {
    let (home, mut free) = mpsc::unbounded_channel();
    for name in ["Rui", "Marta"] {
        let _ = home.send(name);
    }
    while let Some(answer) = letters.recv().await {
        let next = free.try_recv().ok().map(|name| Courier { name, home: home.clone() });
        let _ = answer.send(next); // if nobody waits, he is dropped here, and goes home
    }
}

/// Rui is with Ana. João goes away when Marta already lies in his box. Who comes to Maya?
async fn maya_gets() -> Option<&'static str> {
    let (post, letters) = mpsc::channel(32);
    tokio::spawn(clerk(letters));
    let ask = async || {
        let (answer, window) = oneshot::channel();
        post.send(answer).await.ok()?;
        window.await.ok()?
    };
    let _ana = ask().await;
    let (answer, joao) = oneshot::channel();
    post.send(answer).await.ok()?;
    sleep(Duration::from_millis(1)).await; // the clerk has answered
    drop(joao);
    ask().await.map(|courier| courier.name)
}

/// Exercise 15: goes into the cellar, and does something there.
async fn cellar(key: Arc<Mutex<()>>) {
    let _key = key.lock().await;
    sleep(Duration::from_millis(100)).await;
}

/// His first question has become a task of its own. So the runtime asks it, whatever he does.
async fn oscar_is_ready() -> Duration {
    let (key, begin) = (Arc::new(Mutex::new(())), Instant::now());
    let clara = tokio::spawn(cellar(Arc::clone(&key)));
    sleep(Duration::from_millis(50)).await;
    let mut first = tokio::spawn(cellar(Arc::clone(&key)));
    tokio::select! {
        _ = &mut first => {}
        () = sleep(Duration::from_millis(20)) => cellar(key).await,
    }
    let _ = clara.await;
    begin.elapsed()
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    println!("6. Two letters:");
    how_long("ask().await; ask().await;", async {
        ask().await;
        ask().await;
    })
    .await;
    how_long("let (a, b) = (ask(), ask()); a.await; b.await;", async {
        let (a, b) = (ask(), ask());
        a.await;
        b.await;
    })
    .await;
    how_long("join!(ask(), ask());", async { tokio::join!(ask(), ask()) }).await;
    how_long("let (a, b) = (spawn(ask()), spawn(ask())); ...", async {
        let (a, b) = (tokio::spawn(ask()), tokio::spawn(ask()));
        let _ = a.await;
        let _ = b.await;
    })
    .await;
    println!("7. The bank needs three seconds, and there are 20,000 hands:");
    a_slow_bank(5_000).await;
    a_slow_bank(10_000).await;
    println!("9. Ten seconds of patience, and a bell that rings every five. Over within an hour?");
    println!("   a new sleep(..) in every turn: {}", patience(true).await);
    println!("   the same one, with &mut:       {}", patience(false).await);
    println!("10. The couriers go home by themselves:");
    println!("   Maya gets {:?}", maya_gets().await);
    println!("15. The first question is a task of its own:");
    println!("   Oscar is ready after {} ms", oscar_is_ready().await.as_millis());
}

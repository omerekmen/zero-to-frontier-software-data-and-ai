//! Many people tap in the same moment, and each of them waits for a bank that needs a quarter
//! of a second. The phones run on the same computer, and share its two cores with the server.
//! There are two doors: the one that everybody gets, and one with more room in front of it.
//!
//!     cargo run --release --example burst -- FOLDER

use city::{Bank, Couriers};
use rides::office::Office;
use rides::server::{open, serve};
use std::fmt::Write;
use std::fs;
use std::future::pending;
use std::io;
use std::net::SocketAddr;
use std::path::Path;
use std::sync::Arc;
use std::time::{Duration, Instant};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::Barrier;
use tokio::task::JoinSet;
use words::Day;

/// Everybody has lost one thing, in a ride of his own.
fn evening(folder: &Path, people: usize) {
    let (mut accounts, mut trips, mut day) = (String::new(), String::new(), String::new());
    for n in 0..people {
        let _ = writeln!(accounts, "badge-{n} {n} 2000");
        let _ = writeln!(trips, "{n} {n}");
        let _ = writeln!(day, "found {n} {n} 10 umbrella");
    }
    let _ = fs::create_dir_all(folder);
    for (name, text) in [("accounts.txt", accounts), ("trips.txt", trips), ("day.log", day)] {
        fs::write(folder.join(name), text).expect("a folder for the evening");
    }
}

/// One tap, from the call to the last sign of the answer. Sometimes, the line breaks before.
async fn tap(rides: SocketAddr, n: usize, ready: Arc<Barrier>) -> io::Result<Duration> {
    let letter =
        format!("POST /things/{n}/bring HTTP/1.1\r\nauthorization: Bearer badge-{n}\r\n\r\n");
    ready.wait().await;
    let begin = Instant::now();
    let mut phone = TcpStream::connect(rides).await?;
    phone.write_all(letter.as_bytes()).await?;
    let mut answer = String::new();
    phone.read_to_string(&mut answer).await?;
    assert!(answer.starts_with("HTTP/1.1 201"), "{answer}");
    Ok(begin.elapsed())
}

/// All of them at once. How long do half of them wait, 95 of 100, and the last one? And how many
/// have no answer at all, in all rounds together?
async fn burst(folder: &Path, people: usize, room: bool) -> ([u128; 3], usize) {
    let (mut rounds, mut lost) = (vec![], 0);
    for _ in 0..5 {
        evening(folder, people);
        let ms = Duration::from_millis;
        let (bank, couriers) = (Bank::new(ms(250)), Couriers::new(ms(90), usize::MAX));
        let office = Office::open(folder, Day(12), bank, couriers).expect("a good folder");
        let door = if room { open(0) } else { TcpListener::bind("127.0.0.1:0").await };
        let door = door.expect("a free port");
        let rides = door.local_addr().expect("an address");
        let server = tokio::spawn(serve(Arc::new(office), door, pending()));
        let (ready, mut all) = (Arc::new(Barrier::new(people)), JoinSet::new());
        for n in 0..people {
            all.spawn(tap(rides, n, Arc::clone(&ready)));
        }
        let mut waits: Vec<_> = all.join_all().await.into_iter().flatten().collect();
        waits.sort();
        lost += people - waits.len();
        let of = |share: usize| waits[(waits.len() * share / 100).min(waits.len() - 1)].as_millis();
        rounds.push([of(50), of(95), of(100)]);
        server.abort();
    }
    rounds.sort_by_key(|round| round[1]);
    (rounds[2], lost)
}

#[tokio::main]
async fn main() {
    let folder = std::env::args().nth(1).expect("the name of a folder");
    let folder = Path::new(&folder);
    println!("               room for 128 calls             room for 4,096 calls");
    println!("people    half    95 of 100    the last    half    95 of 100    the last");
    let mut broken = [0, 0];
    for people in [1, 100, 1_000, 3_400] {
        let mut line = format!("{people:6}");
        for room in [false, true] {
            let ([half, most, last], lost) = burst(folder, people, room).await;
            let _ = write!(line, "{half:5} ms{most:10} ms{last:9} ms");
            broken[usize::from(room)] += lost;
        }
        println!("{line}");
    }
    if broken != [0, 0] {
        println!("\nlines that broke without an answer: {} and {}", broken[0], broken[1]);
    }
    let _ = fs::remove_dir_all(folder);
}

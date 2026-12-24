//! A server stands still for one second. Do the testers notice it? The polite ones wait for
//! their answer before they ask again. The honest ones ask when it is time to ask.
//! With the name of a file, it also writes down every tenth question.

use server::load::{Wait, open, place, visit};
use server::visitor::Visitor;
use std::fmt::Write;
use std::thread::{scope, sleep};
use std::time::{Duration, Instant};

const TESTERS: u32 = 10;
const PAUSE: Duration = Duration::from_millis(25); // so often each of them wants to ask
const TIME: Duration = Duration::from_secs(20);

/// A new server, which stands still from the tenth to the eleventh second.
fn new_server() -> (u16, Instant) {
    let begin = Instant::now();
    let still = Duration::from_secs(10)..Duration::from_secs(11);
    let work = move || {
        sleep(Duration::from_millis(5));
        if still.contains(&begin.elapsed()) {
            sleep(still.end - begin.elapsed());
        }
    };
    (open(work), begin)
}

fn polite(port: u16, begin: Instant) -> Vec<Wait> {
    let mut waits = Vec::new();
    let mut visitor = Visitor::new(port).expect("the door is open");
    while begin.elapsed() < TIME {
        let asked = Instant::now();
        visitor.ask("/").expect("an answer");
        waits.push((asked - begin, asked.elapsed()));
        sleep(PAUSE.saturating_sub(asked.elapsed()));
    }
    waits
}

fn show(name: &str, mut waits: Vec<Wait>, table: &mut String) {
    let [typical, slow, last] = [50.0, 99.0, 99.99].map(|part| place(&mut waits, part));
    println!("{name:9}{:7}{typical:9.1} ms{slow:9.1} ms{last:9.0} ms", waits.len());
    waits.sort_unstable();
    for (moment, wait) in waits.iter().step_by(10) {
        let ms = wait.as_secs_f64() * 1e3;
        writeln!(table, "{name},{:.3},{ms:.1}", moment.as_secs_f64()).expect("room for text");
    }
}

fn main() {
    println!("       questions     typical   one of 100     longest");
    let (port, begin) = new_server();
    let waits = scope(|all| {
        let testers: Vec<_> = (0..TESTERS).map(|_| all.spawn(|| polite(port, begin))).collect();
        testers.into_iter().flat_map(|tester| tester.join().unwrap()).collect()
    });
    let mut table = String::from("testers,second,ms\n");
    show("polite", waits, &mut table);
    let (port, begin) = new_server();
    let number = TESTERS * TIME.div_duration_f64(PAUSE) as u32;
    let moments: Vec<Duration> = (0..number).map(|n| PAUSE * n / TESTERS).collect();
    show("honest", visit(port, begin, &moments, 1_000), &mut table);
    if let Some(file) = std::env::args().nth(1) {
        std::fs::write(file, table).expect("a place for the table");
    }
}

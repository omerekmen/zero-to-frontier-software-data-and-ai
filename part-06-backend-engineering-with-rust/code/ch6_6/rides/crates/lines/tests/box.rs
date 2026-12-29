//! What may come back into the box, and who has to wait? These tests need a database:
//! `uv run --frozen shelf.py cargo test -- --include-ignored`

use line::{Line, Place, State};
use lines::{Lines, NoLine};
use std::env;
use std::time::{Duration, Instant};

const SOON: Duration = Duration::from_millis(100);

fn place() -> Place {
    Place::Folder(env::var("SHELF").expect("please start this with shelf.py").into())
}

fn pid(line: &mut Line) -> String {
    let rows = line.ask("SELECT pg_backend_pid()", &[]).expect("an answer");
    rows[0][0].clone().expect("a number")
}

#[test]
#[ignore = "needs a database"]
fn ten_questions_and_only_one_line() {
    let lines = Lines::new(place(), 4);
    let mut seen: Vec<String> =
        (0..10).map(|_| pid(&mut lines.take(SOON).expect("a line"))).collect();
    seen.dedup();
    assert_eq!(seen.len(), 1);
    assert_eq!(lines.open_and_free(), (1, 1));
}

#[test]
#[ignore = "needs a database"]
fn nobody_waits_longer_than_his_patience() {
    let lines = Lines::new(place(), 1);
    let held = lines.take(SOON).expect("a line");
    let begin = Instant::now();
    assert!(matches!(lines.take(SOON), Err(NoLine::TooLate)));
    assert!(begin.elapsed() >= SOON && begin.elapsed() < 5 * SOON);
    drop(held);
    assert!(lines.take(SOON).is_ok());
}

#[test]
#[ignore = "needs a database"]
fn whoever_comes_next_is_not_in_the_middle_of_something() {
    let lines = Lines::new(place(), 1);
    for beginning in ["BEGIN", "BEGIN; SELECT 1/0"] {
        let mut line = lines.take(SOON).expect("a line");
        for question in beginning.split("; ") {
            let _ = line.ask(question, &[]);
        }
        drop(line); // and nobody has said how it ends
        assert_eq!(lines.open_and_free(), (0, 0));
        let mut next = lines.take(SOON).expect("a new line");
        next.ask("SELECT 1", &[]).expect("an answer");
        assert_eq!(next.state(), State::Free);
    }
}

#[test]
#[ignore = "needs a database"]
fn a_dead_line_does_not_come_back() {
    let lines = Lines::new(place(), 1);
    let first = pid(&mut lines.take(SOON).expect("a line"));
    let mut knife = Line::open(&place()).expect("a line");
    knife.ask("SELECT pg_terminate_backend($1)", &[&first]).expect("an answer");
    std::thread::sleep(SOON);
    let mut dead = lines.take(SOON).expect("nobody has looked at it");
    assert!(dead.ask("SELECT 1", &[]).is_err()); // we ask nobody whether he is alive
    drop(dead);
    assert_ne!(pid(&mut lines.take(SOON).expect("a new line")), first);
}

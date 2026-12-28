//! A whole evening: a real server, real letters, and somebody who looks for mistakes.

#![allow(clippy::unwrap_used)]

use rides::office::Office;
use rides::{server, worker};
use std::fs;
use std::io::{Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::thread;
use words::Day;

const ANA: &str = "ana-17";
const JOAO: &str = "joao-04";

/// Ana was in ride 7, and João in ride 8.
fn folder(name: &str) -> PathBuf {
    let folder = std::env::temp_dir().join(format!("rides-{}-{name}", std::process::id()));
    let _ = fs::remove_dir_all(&folder);
    fs::create_dir_all(&folder).unwrap();
    fs::write(
        folder.join("accounts.txt"),
        "ana-17 1 2000\njoao-04 2 500\n",
    )
    .unwrap();
    fs::write(folder.join("trips.txt"), "7 1\n8 2\n").unwrap();
    let day = "found 3 7 10 black umbrella\nfound 4 8 11 a \"red\" wallet\n";
    fs::write(folder.join("day.log"), day).unwrap();
    folder
}

fn open(folder: &Path, today: u32) -> SocketAddr {
    let office: &'static Office = Box::leak(Box::new(Office::open(folder, Day(today)).unwrap()));
    let door: &'static TcpListener = Box::leak(Box::new(TcpListener::bind("127.0.0.1:0").unwrap()));
    let address = door.local_addr().unwrap();
    thread::spawn(move || server::serve(office, door));
    address
}

fn ask(address: SocketAddr, letter: &str) -> String {
    let mut phone = TcpStream::connect(address).unwrap();
    phone.write_all(letter.as_bytes()).unwrap();
    let mut answer = String::new();
    phone.read_to_string(&mut answer).unwrap();
    answer
}

/// The status and the body, for one line of a letter and one badge.
fn say(address: SocketAddr, line: &str, badge: &str) -> (u16, String) {
    let letter = format!("{line} HTTP/1.1\r\nauthorization: Bearer {badge}\r\n\r\n");
    let answer = ask(address, &letter);
    let status = answer.split(' ').nth(1).unwrap().parse().unwrap();
    (status, answer.split_once("\r\n\r\n").unwrap().1.to_owned())
}

#[test]
fn everybody_sees_only_his_own_things() {
    let rides = open(&folder("own"), 12);
    let umbrella = r#"[{"thing":3,"what":"black umbrella","home":"7.20 euros"}]"#;
    assert_eq!(say(rides, "GET /things", ANA), (200, umbrella.into()));
    let wallet = r#"[{"thing":4,"what":"a \"red\" wallet","home":"5.55 euros"}]"#;
    assert_eq!(say(rides, "GET /things", JOAO), (200, wallet.into()));
    assert_eq!(say(rides, "GET /things", "ana-18").0, 401);
}

#[test]
fn the_wallet_of_somebody_else_looks_like_nothing() {
    let rides = open(&folder("nothing"), 12);
    let nothing = say(rides, "POST /things/99/bring", ANA);
    assert_eq!(nothing.0, 404);
    assert_eq!(say(rides, "POST /things/4/bring", ANA), nothing);
    assert_eq!(say(rides, "POST /things/four/bring", ANA), nothing);
}

#[test]
fn after_ninety_days_it_is_gone() {
    let folder = folder("ninety");
    assert_eq!(
        say(open(&folder, 99), "GET /things", ANA)
            .1
            .matches("umbrella")
            .count(),
        1
    );
    assert_eq!(
        say(open(&folder, 100), "GET /things", ANA),
        (200, "[]".into())
    );
    assert_eq!(say(open(&folder, 100), "POST /things/3/bring", ANA).0, 404);
}

#[test]
fn twenty_taps_are_one_wish() {
    let folder = folder("taps");
    let rides = open(&folder, 12);
    let taps: Vec<_> = (0..20)
        .map(|_| thread::spawn(move || say(rides, "POST /things/3/bring", ANA)))
        .collect();
    let answers: Vec<_> = taps.into_iter().map(|tap| tap.join().unwrap()).collect();
    assert_eq!(
        answers.iter().filter(|(status, _)| *status == 201).count(),
        1
    );
    assert_eq!(
        answers.iter().filter(|(status, _)| *status == 200).count(),
        19
    );
    assert!(answers.iter().all(|(_, body)| *body == answers[0].1));
    let day = fs::read_to_string(folder.join("day.log")).unwrap();
    assert_eq!(day.matches("bring 3 1 720 black umbrella\n").count(), 1);
}

#[test]
fn the_next_server_knows_what_the_last_one_has_promised() {
    let folder = folder("next");
    assert_eq!(say(open(&folder, 12), "POST /things/3/bring", ANA).0, 201);
    assert_eq!(say(open(&folder, 12), "POST /things/3/bring", ANA).0, 200);
    // It was promised in time, so it still comes, even if the 90 days are over.
    assert_eq!(say(open(&folder, 200), "POST /things/3/bring", ANA).0, 200);
}

#[test]
fn letters_that_nobody_should_write() {
    let rides = open(&folder("strange"), 12);
    assert!(ask(rides, "HELLO\r\n\r\n").starts_with("HTTP/1.1 400 "));
    let letter = "POST /things/3/bring HTTP/1.1\r\ncontent-length: 3\r\n\r\nabc";
    assert!(ask(rides, letter).starts_with("HTTP/1.1 400 "));
    assert_eq!(say(rides, "GET /health", "").0, 200); // it is still alive
}

#[test]
fn the_worker_goes_on_where_it_stopped() {
    let folder = folder("worker");
    let rides = open(&folder, 12);
    assert_eq!(worker::once(&folder).unwrap(), 0);
    say(rides, "POST /things/3/bring", ANA);
    say(rides, "POST /things/4/bring", JOAO);
    assert_eq!(worker::once(&folder).unwrap(), 2);
    assert_eq!(worker::once(&folder).unwrap(), 0);
    let mails = fs::read_to_string(folder.join("mails.txt")).unwrap();
    assert_eq!(mails.lines().count(), 2);
    assert!(mails.contains("bring thing 3 (black umbrella) to guest 1"));
}

#[test]
fn if_the_power_fails_a_mail_comes_twice_but_none_gets_lost() {
    let folder = folder("power");
    say(open(&folder, 12), "POST /things/3/bring", ANA);
    assert_eq!(worker::once(&folder).unwrap(), 1);
    fs::remove_file(folder.join("worker.place")).unwrap(); // it fell over before it wrote its place
    assert_eq!(worker::once(&folder).unwrap(), 1);
    let mails = fs::read_to_string(folder.join("mails.txt")).unwrap();
    assert_eq!(mails.lines().count(), 2);
}

#[test]
fn if_a_mail_cannot_be_written_the_job_is_not_forgotten() {
    let folder = folder("post");
    say(open(&folder, 12), "POST /things/3/bring", ANA);
    fs::create_dir(folder.join("mails.txt")).unwrap(); // nobody can write into this
    assert!(worker::once(&folder).is_err());
    fs::remove_dir(folder.join("mails.txt")).unwrap();
    assert_eq!(worker::once(&folder).unwrap(), 1);
}

#[test]
fn half_a_line_is_not_a_job_yet() {
    let folder = folder("line");
    let mut day = fs::OpenOptions::new()
        .append(true)
        .open(folder.join("day.log"))
        .unwrap();
    day.write_all(b"bring 3 1 720 black um").unwrap();
    assert_eq!(worker::once(&folder).unwrap(), 0);
    day.write_all(b"brella\n").unwrap();
    assert_eq!(worker::once(&folder).unwrap(), 1);
}

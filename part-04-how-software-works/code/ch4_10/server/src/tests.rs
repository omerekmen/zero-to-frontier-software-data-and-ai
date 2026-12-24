//! Visitors of all kinds come to our three servers. Each of them must survive.

use crate::blocking::{PATIENCE, a_thread_for_each};
use crate::evented;
use crate::rides::Rides;
use crate::talk::{Handler, Question, Reply};
use crate::visitor::Visitor;
use std::io::{ErrorKind, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::Arc;
use std::thread::{self, sleep};
use std::time::{Duration, Instant};
use threads::pool::Pool;

/// The application with one mistake, and with one page that needs time.
fn app() -> Arc<Handler> {
    let rides = Rides::default();
    Arc::new(move |question: &Question| match question.head.target {
        "/mistake" => panic!("our program has a mistake"),
        "/wait" => {
            sleep(Duration::from_millis(100));
            Reply::text(200, "at last\n")
        }
        _ => rides.answer(question),
    })
}

fn open(serve: impl FnOnce(TcpListener) + Send + 'static) -> u16 {
    let door = TcpListener::bind("127.0.0.1:0").unwrap();
    let port = door.local_addr().unwrap().port();
    thread::spawn(move || serve(door));
    port
}

/// A thread for each visitor, an event loop, and a loop with a pool.
fn servers() -> [u16; 3] {
    [
        open(|door| a_thread_for_each(&door, &app())),
        open(|door| evented::all(door, app(), None).unwrap()),
        open(|door| evented::all(door, app(), Some(Pool::new(2, 100))).unwrap()),
    ]
}

fn price(port: u16) -> Vec<u8> {
    let mut visitor = Visitor::new(port).unwrap();
    visitor.ask("/price?city=Lisbon&km=6.4").unwrap().1.to_vec()
}

#[test]
fn a_silent_visitor_does_not_stop_the_others() {
    for port in servers() {
        let _silent: Vec<_> = (0..200).map(|_| Visitor::new(port).unwrap()).collect();
        assert_eq!(price(port), b"9.33\n");
    }
}

#[test]
fn whoever_never_finishes_is_sent_away() {
    for port in servers() {
        let mut slow = TcpStream::connect(("127.0.0.1", port)).unwrap();
        slow.set_read_timeout(Some(Duration::from_millis(20))).unwrap();
        let begin = Instant::now();
        // One byte after the other, each of them long before our patience is over.
        while matches!(slow.read(&mut [0]), Err(error) if error.kind() == ErrorKind::WouldBlock) {
            let _ = slow.write(b"G");
        }
        let time = begin.elapsed();
        assert!(PATIENCE <= time && time < 2 * PATIENCE, "{time:?}");
    }
}

#[test]
fn a_mistake_costs_one_answer_and_not_the_server() {
    for port in servers() {
        let mut visitor = Visitor::new(port).unwrap();
        assert_eq!(visitor.ask("/mistake").unwrap().0, 500);
        assert_eq!(visitor.ask("/price?city=Porto&km=2").unwrap(), (200, &b"4.80\n"[..]));
    }
}

#[test]
fn whoever_leaves_too_early_harms_nobody() {
    for port in servers() {
        for _ in 0..50 {
            let mut rude = TcpStream::connect(("127.0.0.1", port)).unwrap();
            rude.write_all(b"GET /map HTTP/1.1\r\nHost: rides.example\r\n\r\n").unwrap();
            drop(rude); // the map is already on its way
        }
        assert_eq!(price(port), b"9.33\n");
    }
}

#[test]
fn a_full_server_says_no_at_once() {
    let pool = Pool::new(2, 1); // two threads, and one place in the queue
    let port = open(move |door| evented::all(door, app(), Some(pool)).unwrap());
    let visitors: Vec<_> = (0..8)
        .map(|_| {
            thread::spawn(move || {
                let begin = Instant::now();
                let status = Visitor::new(port).unwrap().ask("/wait").unwrap().0;
                (status, begin.elapsed())
            })
        })
        .collect();
    let answers: Vec<_> = visitors.into_iter().map(|one| one.join().unwrap()).collect();
    let (served, refused): (Vec<_>, Vec<_>) =
        answers.iter().partition(|(status, _)| *status == 200);
    assert!((2..=3).contains(&served.len()), "{answers:?}");
    for (status, time) in refused {
        assert_eq!(status, 503);
        assert!(time < Duration::from_millis(100), "{answers:?}");
    }
}

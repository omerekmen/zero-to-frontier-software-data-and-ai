//! How deep can a function call itself, and which call have we never written?
//! Whoever runs out of stack is stopped by the system, so every attempt is a process of its own.

use std::env;
use std::process::{Command, Stdio};
use std::thread;

enum List {
    End,
    Box(Box<List>), // a box that contains the next box
}

fn boxes(number: usize) -> List {
    (0..number).fold(List::End, |rest, _| List::Box(Box::new(rest)))
}

fn count(list: &List) -> usize {
    match list {
        List::End => 0,
        List::Box(rest) => 1 + count(rest),
    }
}

/// Opens one box after the other. Nothing is ever thrown away with something inside.
fn throw_away(mut list: List) -> usize {
    let mut number = 0;
    while let List::Box(rest) = list {
        list = *rest;
        number += 1;
    }
    number
}

fn attempt(name: &str) {
    match name {
        "count 10,000 boxes with calls" => {
            let list = boxes(10_000);
            assert_eq!(count(&list), 10_000);
            throw_away(list);
        }
        "count 1,000,000 boxes with calls" => {
            println!("{}", count(&boxes(1_000_000)));
        }
        "the same with a stack of 1 GiB" => {
            let work = || assert_eq!(count(&boxes(1_000_000)), 1_000_000);
            let large = thread::Builder::new().stack_size(1 << 30).spawn(work);
            large.expect("a thread").join().expect("no panic");
        }
        "make 1,000,000 boxes, and forget them" => drop(boxes(1_000_000)),
        _ => assert_eq!(throw_away(boxes(1_000_000)), 1_000_000),
    }
}

fn main() {
    if let Some(name) = env::args().nth(1) {
        return attempt(&name);
    }
    for name in [
        "count 10,000 boxes with calls",
        "count 1,000,000 boxes with calls",
        "the same with a stack of 1 GiB",
        "make 1,000,000 boxes, and forget them",
        "open 1,000,000 boxes in a loop",
    ] {
        let program = env::current_exe().expect("our own name");
        let mut child = Command::new(program);
        let end = child.arg(name).stdout(Stdio::null()).stderr(Stdio::null()).status();
        println!("{name:40}{}", end.expect("a process"));
    }
}

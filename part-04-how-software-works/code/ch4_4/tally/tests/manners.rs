//! Starts the finished program, as a shell would, and looks at its manners.

use std::io::{Read, Write};
use std::process::{Command, Output, Stdio};

const PROGRAM: &str = env!("CARGO_BIN_EXE_tally");

fn tally(words: &[&str], input: &[u8]) -> Output {
    let mut child = Command::new(PROGRAM)
        .args(words)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    _ = child.stdin.take().unwrap().write_all(input); // it may have ended without reading
    child.wait_with_output().unwrap()
}

#[test]
fn reads_what_comes_and_says_nothing_else() {
    let output = tally(&["-n", "1"], b"Porto\nLisbon\nPorto\n");
    assert_eq!(output.stdout, b"      2 Porto\n");
    assert!(output.stderr.is_empty() && output.status.success());
}

#[test]
fn a_missing_file_is_reported_and_the_others_are_counted() {
    let output = tally(&["Cargo.toml", "not-there"], b"");
    assert_eq!(output.stderr, b"tally: not-there: No such file or directory (os error 2)\n");
    assert!(!output.stdout.is_empty());
    assert_eq!(output.status.code(), Some(1));
}

#[test]
fn wrong_words_give_the_status_2() {
    assert_eq!(tally(&["-n", "many"], b"").status.code(), Some(2));
    assert_eq!(tally(&["-n"], b"").status.code(), Some(2));
}

#[test]
fn stops_quietly_when_nobody_reads_any_more() {
    let many: String = (0..100_000).map(|number| format!("{number}\n")).collect();
    let mut child = Command::new(PROGRAM)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child.stdin.take().unwrap().write_all(many.as_bytes()).unwrap();
    child.stdout.take().unwrap().read_exact(&mut [0; 9]).unwrap(); // the first line, then we go
    let output = child.wait_with_output().unwrap();
    assert!(output.stderr.is_empty() && output.status.success());
}

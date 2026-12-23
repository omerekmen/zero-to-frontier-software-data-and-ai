//! The same two ends, with real sockets. On one computer `post receive`, and on the other one
//! `post send ADDRESS`. The text is one megabyte long.

use postcards::cards::{Receiver, Sender, Time, read, write};
use std::net::UdpSocket;
use std::time::{Duration, Instant};

const WINDOW: usize = 100;

fn receive() -> std::io::Result<()> {
    let socket = UdpSocket::bind("0.0.0.0:9000")?;
    let (mut receiver, mut packet) = (Receiver::default(), [0; 1_500]);
    // After the last card, it stays for two more seconds: perhaps a receipt got lost.
    while let Ok((size, sender)) = socket.recv_from(&mut packet) {
        let Some((number, all, content)) = read(&packet[..size]) else { continue };
        if number >= receiver.next + WINDOW {
            continue; // so far ahead? This is not our sender
        }
        receiver.take(number, content);
        socket.send_to(&packet[..8], sender)?; // the receipt: number and all
        if receiver.next == all {
            socket.set_read_timeout(Some(Duration::from_secs(2)))?;
        }
    }
    println!("{}", sum(&receiver.text));
    Ok(())
}

fn send(address: &str) -> std::io::Result<()> {
    let text: Vec<u8> = (0..1_000_000_u64).map(|n| (n * n / 128) as u8).collect();
    let socket = UdpSocket::bind("0.0.0.0:0")?;
    socket.connect((address, 9_000))?;
    let mut sender = Sender::new(&text, WINDOW, 100_000);
    let (start, all, mut receipt) = (Instant::now(), sender.number_of_cards(), [0; 8]);
    let mut sent = 0;
    while !sender.done() {
        let now = start.elapsed().as_micros() as Time;
        while let Some((number, content)) = sender.card(now) {
            socket.send(&write(number, all, content))?;
            sent += 1;
        }
        let rest = sender.alarm().unwrap_or(now).saturating_sub(now).max(1);
        socket.set_read_timeout(Some(Duration::from_micros(rest)))?;
        if let Ok(size) = socket.recv(&mut receipt)
            && let Some((number, _, _)) = read(&receipt[..size])
        {
            sender.receipt(number);
        }
    }
    let seconds = start.elapsed().as_secs_f64();
    println!("{seconds:.2} s, {all} cards, and {} of them again\n{}", sent - all, sum(&text));
    Ok(())
}

/// Both ends print it, so that we can compare what was sent and what has arrived.
fn sum(text: &[u8]) -> u64 {
    text.iter().map(|byte| u64::from(*byte)).sum()
}

fn main() -> std::io::Result<()> {
    let words: Vec<String> = std::env::args().skip(1).collect();
    match words.iter().map(String::as_str).collect::<Vec<_>>()[..] {
        ["receive"] => receive(),
        ["send", address] => send(address),
        _ => panic!("usage: post receive, or post send ADDRESS"),
    }
}

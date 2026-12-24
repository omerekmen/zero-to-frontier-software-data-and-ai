//! A name server with a million names in its memory: serve ADDRESS [NAMES]

use names::message::Message;
use std::collections::HashMap;
use std::net::{Ipv4Addr, UdpSocket};

const ANSWER: u16 = 0x8400; // an answer, from the owner of the zone
const NOTHING: u16 = 0x8403; // and there is no such name

/// c17.example. as it stands in a message
fn name(number: u32) -> Vec<u8> {
    let first = format!("c{number}");
    let mut bytes = vec![first.len() as u8];
    bytes.extend(first.bytes());
    bytes.extend(b"\x07example\0");
    bytes
}

fn main() -> std::io::Result<()> {
    let mut arguments = std::env::args().skip(1);
    let address = arguments.next().expect("ADDRESS");
    let names = arguments.next().map_or(1_000_000, |n| n.parse().expect("a number"));
    let mut book: HashMap<Box<[u8]>, Ipv4Addr> = HashMap::with_capacity(names as usize);
    for number in 0..names {
        book.insert(name(number).into(), Ipv4Addr::from(0x0a00_0000 + number));
    }
    let door = UdpSocket::bind(address)?;
    println!("ready with {names} names");
    let mut packet = [0; 1232];
    loop {
        let (length, visitor) = door.recv_from(&mut packet)?;
        let Ok(question) = Message::read(&packet[..length]) else { continue };
        if question.flags & 0x8000 != 0 {
            continue; // never answer an answer
        }
        // After the first 12 bytes come the name, and four bytes for the kind and the group.
        let end = question.question_end();
        let kind = question.kind;
        packet[12..end - 4].make_ascii_lowercase();
        let found = book.get(&packet[12..end - 4]).filter(|_| kind == 1);
        let flags = if found.is_some() { ANSWER } else { NOTHING };
        packet[2..4].copy_from_slice(&flags.to_be_bytes());
        packet[6..12].copy_from_slice(&[0, found.is_some().into(), 0, 0, 0, 0]);
        let mut size = end;
        if let Some(address) = found {
            // the same name as in the question, kind A, for 3600 seconds, four bytes
            packet[size..size + 12].copy_from_slice(b"\xc0\x0c\0\x01\0\x01\0\0\x0e\x10\0\x04");
            packet[size + 12..size + 16].copy_from_slice(&address.octets());
            size += 16;
        }
        door.send_to(&packet[..size], visitor)?;
    }
}

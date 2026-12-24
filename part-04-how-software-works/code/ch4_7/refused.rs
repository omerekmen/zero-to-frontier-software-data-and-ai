//! The compiler refuses this program, and it is right: the names would be lost.

use names::message::{Message, Name};
use std::net::UdpSocket;

fn main() -> std::io::Result<()> {
    let door = UdpSocket::bind("127.0.0.1:5300")?;
    let mut seen: Vec<Name> = Vec::new();
    let mut packet = [0; 1232];
    loop {
        let (length, _) = door.recv_from(&mut packet)?;
        if let Ok(message) = Message::read(&packet[..length]) {
            seen.push(message.name);
        }
    }
}

//! This must not compile: a letter is read, and nobody asks whether its seal was good.

use seal::{Key, Receiver};

fn main() {
    let mut receiver = Receiver::new(Key::new([7; 32]));
    let text: Vec<u8> = receiver.open(b"some letter from the wire", b"");
    println!("{}", String::from_utf8_lossy(&text));
}

//! This must not compile: two sides that would give the same number to different letters.

use seal::{Key, Sender};

fn main() {
    let key = Key::new([7; 32]);
    let mut to_maya = Sender::new(key);
    let mut to_ana = Sender::new(key);
    to_maya.close(b"Ben comes in 4 minutes.", b"");
    to_ana.close(b"Ben comes in 9 minutes.", b"");
}

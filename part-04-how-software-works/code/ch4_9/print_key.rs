//! This must not compile: a key in a log.

use seal::Key;

fn main() {
    let key = Key::new([7; 32]);
    println!("we use the key {key:?}");
}

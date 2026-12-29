//! Somebody falls asleep with the key of the shelf in his hand.

use std::sync::{Arc, Mutex};
use std::time::Duration;
use tokio::time::sleep;

#[tokio::main]
async fn main() {
    let shelf = Arc::new(Mutex::new(vec!["black umbrella"]));
    tokio::spawn(async move {
        let mut things = shelf.lock().unwrap();
        sleep(Duration::from_millis(250)).await; // the bank
        things.clear();
    });
}

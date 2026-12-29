//! João writes slowly: first half of a line, and then the other half. Meanwhile, somebody rings
//! a bell. Who still has the first half afterwards?
//!
//!     cargo run --example half_letter

use std::pin::pin;
use std::time::Duration;
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader, DuplexStream, duplex};
use tokio::time::{interval, sleep};

const LINE: [&str; 2] = ["POST /things", "/4/bring\n"];

/// Between the two halves, the bell rings three times.
fn joao() -> BufReader<DuplexStream> {
    let (mut his, ours) = duplex(100);
    tokio::spawn(async move {
        for half in LINE {
            his.write_all(half.as_bytes()).await.expect("we listen");
            sleep(Duration::from_millis(100)).await;
        }
    });
    BufReader::new(ours)
}

/// At every ring, the reader is dropped, and a new one begins. The text belongs to the reader.
async fn the_text_belongs_to_the_reader() -> String {
    let (mut line, mut bell) = (joao(), interval(Duration::from_millis(30)));
    loop {
        let read = async {
            let mut text = String::new();
            let _ = line.read_line(&mut text).await;
            text
        };
        tokio::select! {
            text = read => return text,
            _ = bell.tick() => {}
        }
    }
}

/// The same, but what has arrived lies in `lines`, and not in the arms of the reader.
async fn the_text_stays_on_the_table() -> String {
    let (mut lines, mut bell) = (joao().lines(), interval(Duration::from_millis(30)));
    loop {
        tokio::select! {
            text = lines.next_line() => return text.expect("a line").unwrap_or_default(),
            _ = bell.tick() => {}
        }
    }
}

/// Nobody is dropped: the same reader goes on after every ring.
async fn the_same_reader_goes_on() -> String {
    let (mut line, mut bell) = (joao(), interval(Duration::from_millis(30)));
    let mut read = pin!(async {
        let mut text = String::new();
        let _ = line.read_line(&mut text).await;
        text
    });
    loop {
        tokio::select! {
            text = &mut read => return text,
            _ = bell.tick() => {}
        }
    }
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    println!("a new reader after every ring:  {:?}", the_text_belongs_to_the_reader().await);
    println!("the text stays on the table:    {:?}", the_text_stays_on_the_table().await);
    println!("the same reader goes on:        {:?}", the_same_reader_goes_on().await);
}

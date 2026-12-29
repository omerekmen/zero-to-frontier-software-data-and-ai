//! Whoever has fallen asleep must not be carried away.

use std::pin::Pin;
use std::task::{Context, Waker};

fn main() {
    let mut work = async {
        let text = *b"black umbrella";
        let what = &text[6..]; // it points at words that lie in the same task
        std::future::ready(()).await;
        println!("{}", String::from_utf8_lossy(what));
    };
    let mut context = Context::from_waker(Waker::noop());
    let _ = Pin::new(&mut work).poll(&mut context);
}

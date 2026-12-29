//! One key, and nobody holds it for ever. Still, everything stands still.
//!
//!     cargo run --example locked_out

use std::pin::pin;
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::Mutex;
use tokio::time::{sleep, timeout};

const SHORT: Duration = Duration::from_millis(100);

/// Goes into the cellar, and does something there.
async fn cellar(key: &Mutex<()>) {
    let _key = key.lock().await;
    sleep(SHORT).await;
}

/// Oscar asks for the key. After a while, he does something else, and needs the key for it, too.
/// His first question still stands in the queue.
async fn both_questions(key: &Mutex<()>) {
    let mut first = pin!(cellar(key));
    tokio::select! {
        () = &mut first => {}
        () = sleep(SHORT) => cellar(key).await, // `first` still lives, but nobody looks at it
    }
}

/// The same, but he takes his first question back.
async fn one_question(key: &Mutex<()>) {
    tokio::select! {
        () = cellar(key) => {}
        () = sleep(SHORT) => cellar(key).await,
    }
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    for (name, two) in [("his first question waits", true), ("he takes it back", false)] {
        let key = Arc::new(Mutex::new(()));
        let clara = {
            let key = Arc::clone(&key);
            tokio::spawn(async move {
                let _key = key.lock().await;
                sleep(3 * SHORT).await;
            })
        };
        sleep(SHORT / 2).await; // now Clara is in the cellar
        let oscar =
            async { if two { both_questions(&key).await } else { one_question(&key).await } };
        let done = timeout(Duration::from_secs(3_600), oscar).await.is_ok();
        let clara = clara.is_finished();
        let oscar = if done { "is ready" } else { "still waits after an hour" };
        println!("{name:26} Clara has gone home: {clara}, Oscar {oscar}");
    }
}

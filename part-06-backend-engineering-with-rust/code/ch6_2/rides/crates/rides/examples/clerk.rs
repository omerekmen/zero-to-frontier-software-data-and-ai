//! The couriers belong to a clerk. Whoever needs one writes a letter to him.
//!
//!     cargo run --example clerk

use std::collections::VecDeque;
use std::future::poll_fn;
use std::pin::pin;
use std::task::Poll;
use tokio::sync::{mpsc, oneshot};
use tokio::task::yield_now;

type Courier = &'static str;

/// What can stand in a letter?
enum Letter {
    /// I need a courier, and here is a stick to wake me up.
    Need(oneshot::Sender<Option<Courier>>),
    /// He is back.
    Back(Courier),
}

/// Nobody else touches the list. So it needs no lock.
async fn clerk(mut letters: mpsc::Receiver<Letter>) {
    let mut free = VecDeque::from(["Rui", "Marta"]);
    while let Some(letter) = letters.recv().await {
        match letter {
            Letter::Need(answer) => {
                if let Err(Some(courier)) = answer.send(free.pop_front()) {
                    free.push_front(courier); // nobody waits for him any more, so he stays free
                }
            }
            Letter::Back(courier) => free.push_back(courier),
        }
    }
}

/// Writes a letter, and sleeps until the answer is here.
async fn ask(post: &mpsc::Sender<Letter>) -> Option<Courier> {
    let (answer, window) = oneshot::channel();
    post.send(Letter::Need(answer)).await.ok()?;
    window.await.ok()?
}

/// Ana has one courier, and the other one is free. João asks for him, and goes away. Is he still
/// there when Maya asks?
async fn evening(answered: bool) -> Option<Courier> {
    let (post, letters) = mpsc::channel(32); // never more than 32 letters in the box
    tokio::spawn(clerk(letters));
    let ana = ask(&post).await?;
    {
        let mut joao = pin!(ask(&post));
        poll_fn(|context| Poll::Ready(joao.as_mut().poll(context).is_ready())).await;
        if answered {
            yield_now().await; // the clerk reads the letter, and answers. João is still asleep
        }
    } // here, João is thrown away
    let maya = ask(&post).await;
    post.send(Letter::Back(ana)).await.ok()?;
    maya
}

#[tokio::main(flavor = "current_thread")]
async fn main() {
    let (early, late) = (evening(false).await, evening(true).await);
    println!("João goes away before his letter has been read:       Maya gets {early:?}");
    println!("João goes away when the answer is already in his box: Maya gets {late:?}");
}

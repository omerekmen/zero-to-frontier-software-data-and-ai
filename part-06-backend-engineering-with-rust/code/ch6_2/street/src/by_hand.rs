//! One wish, written twice: once as an `async fn`, and once by hand.

use crate::{Nap, nap};
use std::pin::Pin;
use std::task::{Context, Poll, ready};
use std::time::Duration;

/// The bank holds this money for us.
#[derive(Debug, PartialEq, Eq)]
pub struct Hold(pub u32);

/// Somebody is free, and this is his name.
#[derive(Debug, PartialEq, Eq)]
pub struct Courier(pub &'static str);

/// A neighbour whom we have asked. He answers after a while.
#[derive(Debug)]
pub struct Asked<T> {
    nap: Nap,
    answer: Option<T>,
}

impl<T: Unpin> Future for Asked<T> {
    type Output = T;

    fn poll(mut self: Pin<&mut Self>, context: &mut Context<'_>) -> Poll<T> {
        ready!(Pin::new(&mut self.nap).poll(context));
        Poll::Ready(self.answer.take().expect("nobody asks after the answer"))
    }
}

fn after<T>(ms: u64, answer: T) -> Asked<T> {
    Asked { nap: nap(Duration::from_millis(ms)), answer: Some(answer) }
}

/// The bank needs 250 milliseconds.
pub fn bank(cents: u32) -> Asked<Hold> {
    after(250, Hold(cents))
}

/// The couriers need 90 milliseconds.
pub fn couriers() -> Asked<Courier> {
    after(90, Courier("Ben"))
}

/// As we write it.
pub async fn bring(cents: u32) -> String {
    let money = bank(cents).await;
    let courier = couriers().await;
    format!("{} comes, and the bank holds {} cents", courier.0, money.0)
}

/// As the compiler builds it: one room for every place where somebody can sleep, and in every
/// room only what is still needed there.
#[derive(Debug)]
pub enum Bring {
    /// Nobody has looked at it yet, so nothing has happened.
    Fresh {
        /// What does it cost?
        cents: u32,
    },
    /// The first `await`.
    AtTheBank {
        /// The bank is working.
        asked: Asked<Hold>,
    },
    /// The second `await`.
    AtTheCouriers {
        /// We need it again at the end.
        money: Hold,
        /// Somebody looks for a courier.
        asked: Asked<Courier>,
    },
    /// It has given its answer.
    Done,
}

impl Future for Bring {
    type Output = String;

    fn poll(mut self: Pin<&mut Self>, context: &mut Context<'_>) -> Poll<String> {
        loop {
            let next = match &mut *self {
                Bring::Fresh { cents } => Bring::AtTheBank { asked: bank(*cents) },
                Bring::AtTheBank { asked } => {
                    let money = ready!(Pin::new(asked).poll(context));
                    Bring::AtTheCouriers { money, asked: couriers() }
                }
                Bring::AtTheCouriers { money, asked } => {
                    let courier = ready!(Pin::new(asked).poll(context));
                    let says = format!("{} comes, and the bank holds {} cents", courier.0, money.0);
                    *self = Bring::Done;
                    return Poll::Ready(says);
                }
                Bring::Done => panic!("nobody asks after the answer"),
            };
            *self = next;
        }
    }
}

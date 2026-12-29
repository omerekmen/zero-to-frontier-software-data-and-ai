//! Whoever listens to our news.
//!
//! We keep no news for him. All of them lie on the shelf anyway, and he has a bookmark. So a
//! listener who is slow costs no more than one who is quick. And it does not matter in which house
//! somebody has found something.

use crate::{Bookmark, Item};
use accounts::Account;
use futures_util::{Stream, stream};
use office::{Bell, Office};
use shelf::Wanted;
use std::sync::Arc;
use std::time::Duration;
use std::vec;
use tokio::sync::watch;
use tokio::time::sleep;
use words::Thing;

/// So many things, he takes from the shelf at once.
const HANDFUL: usize = 20;
/// If the shelf does not answer, he looks again after this time.
const AGAIN: Duration = Duration::from_millis(200);

struct Listener {
    office: Arc<Office>,
    account: Account,
    seen: Thing,
    hand: vec::IntoIter<office::Mine>,
    bell: Bell,
    closing: watch::Receiver<bool>,
}

/// A stream is a loop that somebody else turns. If nobody asks for the next thing, nothing happens.
pub fn listen(
    office: &Arc<Office>,
    account: Account,
    after: Option<Bookmark>,
    closing: watch::Receiver<bool>,
) -> impl Stream<Item = Item> + Send + use<> {
    let seen = Thing(after.map_or(0, |after| after.0));
    let (bell, hand, office) = (office.found(), vec![].into_iter(), Arc::clone(office));
    let listener = Listener { office, account, seen, hand, bell, closing };
    stream::unfold(listener, Listener::next)
}

impl Listener {
    async fn next(mut self) -> Option<(Item, Self)> {
        loop {
            if let Some(mine) = self.hand.next() {
                return Some((mine.into(), self));
            }
            // First we say that we have heard the bell, and then we look. The other way round, we
            // could miss something that comes in between.
            self.bell.heard();
            let everything = Wanted::default();
            let handful = self.office.mine(self.account, self.seen, HANDFUL, &everything).await;
            let Ok(handful) = handful else {
                sleep(AGAIN).await;
                continue;
            };
            self.seen = handful.seen;
            if handful.mine.is_empty() {
                tokio::select! {
                    () = self.bell.rings_for(self.account.guest.0) => {}
                    _ = self.closing.wait_for(|closing| *closing) => return None,
                }
            }
            self.hand = handful.mine.into_iter();
        }
    }
}

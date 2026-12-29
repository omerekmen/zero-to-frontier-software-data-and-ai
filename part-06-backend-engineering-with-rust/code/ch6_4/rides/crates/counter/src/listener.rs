//! Whoever listens to our news.
//!
//! We keep no news for him. All of them lie on the shelf anyway, and he has a bookmark. So a
//! listener who is slow costs no more than one who is quick.

use crate::{Bookmark, Item};
use accounts::Account;
use futures_util::{Stream, stream};
use office::Office;
use std::sync::Arc;
use std::vec;
use tokio::sync::watch;
use words::Thing;

/// So many things, he takes from the shelf at once.
const HANDFUL: usize = 20;

struct Listener {
    office: Arc<Office>,
    account: Account,
    seen: Thing,
    hand: vec::IntoIter<office::Mine>,
    news: watch::Receiver<u32>,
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
    let (news, hand, office) = (office.news(), vec![].into_iter(), Arc::clone(office));
    let listener = Listener { office, account, seen, hand, news, closing };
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
            self.news.borrow_and_update();
            let handful = self.office.mine(self.account, self.seen, HANDFUL, |_| true);
            self.seen = handful.seen;
            if handful.mine.is_empty() {
                tokio::select! {
                    news = self.news.changed() => news.ok()?,
                    _ = self.closing.wait_for(|closing| *closing) => return None,
                }
            }
            self.hand = handful.mine.into_iter();
        }
    }
}

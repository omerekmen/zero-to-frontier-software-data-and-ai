//! The counter: everything that a program of somebody else may ask.
//!
//! No language stands here. Nothing in this crate knows what JSON is, or HTTP, or gRPC. So
//! whatever the two doors have to agree about, they find here.

mod fields;
mod listener;

pub use fields::{Bell, Bookmark, Floor, Kind, Limit};

use accounts::Account;
use futures_util::Stream;
use office::{Mine, Office, Wish};
use rules::Why;
use std::collections::BTreeMap;
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::Duration;
use tokio::runtime::Handle;
use tokio::sync::watch;
use tokio::time::timeout;
use words::{Cents, Day, Thing};

/// After this time, a program hears that we are still working on it.
const BUDGET: Duration = Duration::from_millis(500);

/// Somebody whose badge we know. Nobody can make one without a badge.
#[derive(Debug, Clone, Copy)]
pub struct Caller(Account);

/// Something that was left in a car.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Item {
    /// Its number.
    pub thing: Thing,
    /// What kind of thing is it?
    pub kind: Kind,
    /// What is it, in the words of whoever has found it?
    pub what: String,
    /// On which day did we find it?
    pub day: Day,
    /// What does it cost to bring it home?
    pub cents: Cents,
}

impl From<Mine> for Item {
    fn from(Mine { thing, what, day, cents }: Mine) -> Self {
        Self { thing, kind: Kind::of(&what), what, day, cents }
    }
}

/// Which things does somebody want to see?
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Search {
    /// Only this kind.
    pub kind: Option<Kind>,
    /// Only what comes behind this bookmark.
    pub after: Option<Bookmark>,
    /// So many at once.
    pub limit: Option<Limit>,
}

/// One page of things.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Page {
    /// The things.
    pub items: Vec<Item>,
    /// So far, we have looked. If you go on from here, nothing is missing, and nothing comes twice.
    pub seen: Bookmark,
    /// Is there more behind it?
    pub more: bool,
}

/// Where shall we ring? Nobody can make one that is wrong.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Order {
    /// The name at the bell.
    pub ring: Bell,
    /// The floor. If nobody has said one, the courier asks at the door.
    pub floor: Option<Floor>,
}

/// How far is it?
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum State {
    /// We have your wish, and we are still working on it.
    Asked,
    /// A courier has it.
    OnItsWay,
}

/// Something that is going home.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Delivery {
    /// Which thing?
    pub thing: Thing,
    /// How far is it?
    pub state: State,
    /// What does it cost?
    pub cents: Cents,
    /// Where will the courier ring?
    pub order: Option<Order>,
}

/// The answer to a wish.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Brought {
    /// Was this the first time?
    pub first: bool,
    /// And what has become of it.
    pub delivery: Delivery,
}

/// We do not know this badge.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Stranger;

impl Stranger {
    /// The words for it.
    #[must_use]
    pub const fn why(self) -> Why {
        Why { word: "who-are-you", title: "Please show a badge that we know" }
    }
}

/// There is nothing here, or it is not yours. We do not say which.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Nothing;

impl Nothing {
    /// The words for it.
    #[must_use]
    pub const fn why(self) -> Why {
        Why { word: "nothing-here", title: "There is nothing here, or it is not yours" }
    }
}

/// Why we cannot bring it home.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NotBrought {
    /// There is nothing here, or it is not yours. We do not say which.
    Nothing,
    /// No courier is free.
    Courier,
    /// We could not store it. So it has not happened.
    NotStored,
    /// Too many people are here.
    Full,
}

impl NotBrought {
    /// The words for it.
    #[must_use]
    pub const fn why(self) -> Why {
        match self {
            Self::Nothing => Nothing.why(),
            Self::Courier => Why { word: "no-courier", title: "No courier is free at the moment" },
            Self::NotStored => {
                Why { word: "not-stored", title: "We could not store it, so it has not happened" }
            }
            Self::Full => {
                Why { word: "too-many", title: "Too many people are here. Please come back later" }
            }
        }
    }
}

impl From<office::No> for NotBrought {
    fn from(no: office::No) -> Self {
        match no {
            office::No::Nothing => Self::Nothing,
            office::No::Courier => Self::Courier,
            office::No::NotStored => Self::NotStored,
            office::No::Full => Self::Full,
        }
    }
}

/// Here, programs may ask.
#[derive(Debug)]
pub struct Counter {
    office: Arc<Office>,
    home: Handle,
    orders: Mutex<BTreeMap<Thing, Order>>,
    closing: watch::Receiver<bool>,
}

impl Counter {
    /// Opens the counter in front of this office. When `closing` becomes true, everybody who
    /// listens to our news goes home. Whoever opens it must be at home in a runtime that lives
    /// until the end of the day.
    #[must_use]
    pub fn new(office: Arc<Office>, closing: watch::Receiver<bool>) -> Self {
        Self { office, home: Handle::current(), orders: Mutex::default(), closing }
    }

    /// Who is asking?
    ///
    /// # Errors
    /// [`Stranger`]
    pub fn who(&self, badge: &str) -> Result<Caller, Stranger> {
        self.office.who(badge).map(Caller).ok_or(Stranger)
    }

    /// What this caller has left behind, page by page.
    #[must_use]
    pub fn list(&self, caller: Caller, search: &Search) -> Page {
        let after = Thing(search.after.map_or(0, |after| after.0));
        let most = search.limit.unwrap_or_default().0;
        let wanted = |what: &str| search.kind.is_none_or(|kind| kind == Kind::of(what));
        let handful = self.office.mine(caller.0, after, most, wanted);
        let items = handful.mine.into_iter().map(Item::from).collect();
        Page { items, seen: Bookmark(handful.seen.0), more: handful.more }
    }

    /// One thing.
    ///
    /// # Errors
    /// [`Nothing`]
    pub fn one(&self, caller: Caller, thing: Thing) -> Result<Item, Nothing> {
        self.office.one(caller.0, thing).map(Item::from).ok_or(Nothing)
    }

    /// Please bring it home. This says how it should be in the end, so twice is the same as once.
    ///
    /// # Errors
    /// See [`NotBrought`].
    pub async fn bring(
        &self,
        caller: Caller,
        thing: Thing,
        order: Order,
    ) -> Result<Brought, NotBrought> {
        let mut wish = {
            let _at_home = self.home.enter();
            self.office.bring(caller.0, thing)?
        };
        self.orders().insert(thing, order); // the last one counts, until the courier rings
        if let Ok(Err(no)) = timeout(BUDGET, wish.result()).await {
            return Err(no.into());
        }
        let delivery = self.state_of(caller, thing, &wish).ok_or(NotBrought::Nothing)?;
        Ok(Brought { first: wish.first, delivery })
    }

    /// What has become of it?
    ///
    /// # Errors
    /// [`Nothing`]
    pub fn delivery(&self, caller: Caller, thing: Thing) -> Result<Delivery, Nothing> {
        let wish = self.office.wish(caller.0, thing).ok_or(Nothing)?;
        self.state_of(caller, thing, &wish).ok_or(Nothing)
    }

    fn state_of(&self, caller: Caller, thing: Thing, wish: &Wish) -> Option<Delivery> {
        let cents = self.office.one(caller.0, thing)?.cents;
        let state = if wish.is_open() { State::Asked } else { State::OnItsWay };
        Some(Delivery { thing, state, cents, order: self.orders().get(&thing).cloned() })
    }

    /// First everything behind this bookmark, and then whatever we find from now on. Nobody hears
    /// the end of it, until he hangs up, or until we close.
    pub fn watch(
        &self,
        caller: Caller,
        after: Option<Bookmark>,
    ) -> impl Stream<Item = Item> + Send + use<> {
        listener::listen(&self.office, caller.0, after, self.closing.clone())
    }

    fn orders(&self) -> MutexGuard<'_, BTreeMap<Thing, Order>> {
        self.orders.lock().expect("nobody falls over while he holds the orders")
    }
}

/// The date of one of our days, as programs write it. The first one was December 1, 2026.
#[must_use]
pub fn date(Day(day): Day) -> String {
    let (mut year, mut left) = (2026, 334 + day); // the number of the day in its year
    loop {
        let leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
        let months = [31, 28 + u32::from(leap), 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
        for (month, days) in (1..).zip(months) {
            if left <= days {
                return format!("{year}-{month:02}-{left:02}");
            }
            left -= days;
        }
        year += 1;
    }
}

#[cfg(test)]
mod tests {
    use super::date;
    use words::Day;

    #[test]
    fn days_become_dates() {
        assert_eq!(date(Day(1)), "2026-12-01");
        assert_eq!(date(Day(12)), "2026-12-12");
        assert_eq!(date(Day(31)), "2026-12-31");
        assert_eq!(date(Day(32)), "2027-01-01");
        assert_eq!(date(Day(31 + 365 + 60)), "2028-02-29");
    }
}

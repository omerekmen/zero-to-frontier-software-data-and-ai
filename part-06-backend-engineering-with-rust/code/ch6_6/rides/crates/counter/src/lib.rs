//! The counter: everything that a program of somebody else may ask.
//!
//! No language stands here. Nothing in this crate knows what JSON is, or HTTP, or gRPC. So
//! whatever the two doors have to agree about, they find here.
//!
//! It comes from chapter 6.4. Since the shelf stands in another room, every question waits for its
//! answer, and every question can also hear that the shelf does not answer.

#[path = "../../../../../ch6_4/rides/crates/counter/src/fields.rs"]
mod fields;
mod listener;

pub use fields::{Bell, Bookmark, Floor, Kind, Limit};

use accounts::Account;
use futures_util::Stream;
use office::{Mine, Office};
use rules::{Field, Given, Why};
use shelf::{Date, Wanted};
use std::sync::Arc;
use std::time::Duration;
use tokio::runtime::Handle;
use tokio::sync::watch;
use tokio::time::timeout;
use words::{Cents, Thing};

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
    pub day: Date,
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

/// The shelf does not answer. The paper says that this can happen on every page.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Down;

impl Down {
    /// The words for it.
    #[must_use]
    pub const fn why(self) -> Why {
        Why {
            word: "not-now",
            title: "We cannot look at the moment. Please ask again a little later",
        }
    }
}

/// A no that stands on the paper, or the shelf does not answer.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Or<No> {
    /// This one stands on the paper.
    No(No),
    /// And this one can always happen.
    Down,
}

impl From<office::Down> for Down {
    fn from(_: office::Down) -> Self {
        Self
    }
}

impl<No> From<office::Down> for Or<No> {
    fn from(_: office::Down) -> Self {
        Self::Down
    }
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

impl From<office::No> for Or<NotBrought> {
    fn from(no: office::No) -> Self {
        match no {
            office::No::Nothing => Self::No(NotBrought::Nothing),
            office::No::Full => Self::No(NotBrought::Full),
            office::No::Down => Self::Down,
        }
    }
}

/// Here, programs may ask.
#[derive(Debug)]
pub struct Counter {
    office: Arc<Office>,
    home: Handle,
    closing: watch::Receiver<bool>,
}

impl Counter {
    /// Opens the counter in front of this office. When `closing` becomes true, everybody who
    /// listens to our news goes home. Whoever opens it must be at home in a runtime that lives
    /// until the end of the day.
    #[must_use]
    pub fn new(office: Arc<Office>, closing: watch::Receiver<bool>) -> Self {
        Self { office, home: Handle::current(), closing }
    }

    /// Who is asking?
    ///
    /// # Errors
    /// [`Stranger`]
    pub async fn who(&self, badge: &str) -> Result<Caller, Or<Stranger>> {
        self.office.who(badge).await?.map(Caller).ok_or(Or::No(Stranger))
    }

    /// What this caller has left behind, page by page.
    ///
    /// # Errors
    /// [`Down`]
    pub async fn list(&self, caller: Caller, search: &Search) -> Result<Page, Down> {
        let after = Thing(search.after.map_or(0, |after| after.0));
        let most = search.limit.unwrap_or_default().0;
        let wanted = search.kind.map(last_words).unwrap_or_default();
        let handful = self.office.mine(caller.0, after, most, &wanted).await?;
        let items = handful.mine.into_iter().map(Item::from).collect();
        Ok(Page { items, seen: Bookmark(handful.seen.0), more: handful.more })
    }

    /// One thing.
    ///
    /// # Errors
    /// [`Nothing`]
    pub async fn one(&self, caller: Caller, thing: Thing) -> Result<Item, Or<Nothing>> {
        self.office.one(caller.0, thing).await?.map(Item::from).ok_or(Or::No(Nothing))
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
    ) -> Result<Brought, Or<NotBrought>> {
        let mut bell = self.office.brought(); // first we listen, and then we ask
        let (ring, floor) = (order.ring.name().to_owned(), order.floor.map(|n| n.number().into()));
        let asked = {
            let office = Arc::clone(&self.office);
            let bring = async move { office.bring(caller.0, thing, ring, floor).await };
            self.home.spawn(bring).await.unwrap_or(Err(office::No::Down))?
        };
        if asked.courier.is_none() {
            // Somebody asks the bank and the couriers, here or in another house. The bell says when
            // there is something to see.
            let _ = timeout(BUDGET, bell.rings_for(thing.0)).await;
        }
        match self.delivery(caller, thing).await {
            Ok(delivery) => Ok(Brought { first: asked.first, delivery }),
            Err(Or::No(Nothing)) => Err(Or::No(NotBrought::Courier)), // the wish is gone again
            Err(Or::Down) => Err(Or::Down),
        }
    }

    /// What has become of it?
    ///
    /// # Errors
    /// [`Nothing`]
    pub async fn delivery(&self, caller: Caller, thing: Thing) -> Result<Delivery, Or<Nothing>> {
        let row = self.office.delivery(caller.0, thing).await?.ok_or(Or::No(Nothing))?;
        // Whatever comes out of a table goes through the same rules as what comes in at the door.
        let floor = row.floor.map(|floor| Floor::read(Given::Whole(floor.into())));
        let order = Bell::read(Given::Text(&row.ring)).ok();
        let order = order.map(|ring| Order { ring, floor: floor.and_then(Result::ok) });
        let state = if row.courier.is_some() { State::OnItsWay } else { State::Asked };
        Ok(Delivery { thing, state, cents: Cents(row.cents.cast_unsigned()), order })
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
}

/// All last words that we know. To which kind each of them belongs, only [`Kind::of`] says.
const LAST_WORDS: [&str; 11] = [
    "umbrella", "wallet", "phone", "key", "keys", "coat", "glove", "gloves", "hat", "jacket",
    "scarf",
];

/// The database does not know our kinds. But it can compare the last word.
fn last_words(kind: Kind) -> Wanted {
    let all_others = kind == Kind::Other;
    let ours = |word: &&str| all_others || Kind::of(word) == kind;
    let words = LAST_WORDS.iter().filter(|word| ours(word)).map(|&word| word.to_owned());
    Wanted { last_words: Some(words.collect()), all_others }
}

/// The date of one of our days, as programs write it.
#[must_use]
pub fn date(day: Date) -> String {
    day.to_string()
}

#[cfg(test)]
mod tests {
    use super::{Kind, date, last_words};
    use shelf::Date;

    #[test]
    fn days_become_dates() {
        let day = Date::from_ordinal_date(2026, 345).expect("a day");
        assert_eq!(date(day), "2026-12-11");
    }

    #[test]
    fn every_last_word_belongs_to_one_kind() {
        let words = |kind| last_words(kind).last_words.unwrap_or_default();
        assert_eq!(words(Kind::Umbrella), ["umbrella"]);
        assert_eq!(words(Kind::Keys), ["key", "keys"]);
        let known: usize = Kind::ALL.into_iter().map(|kind| words(kind).len()).sum();
        assert_eq!(known, 2 * words(Kind::Other).len()); // everything else is none of them
        assert!(last_words(Kind::Other).all_others);
    }
}

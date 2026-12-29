//! What we promise: everything that comes in, and everything that goes out.

use counter::{Bell, Bookmark, Floor, Item, Kind, Limit, Page};
use paper::{Names, Shape, Value, answers, promise, refusals};
use rules::Why;
use serde::Serialize;
use words::Cents;

promise! {
    /// Where shall the courier ring?
    pub question Order for counter::Order {
        /// The name at the bell.
        must ring: Bell,
        /// The floor. 0 is the ground floor. If nobody says it, the courier asks at the door.
        may floor: Floor,
    }
}

promise! {
    /// Which things do you want to see?
    pub question Search for counter::Search {
        /// Only this kind.
        may kind: Kind,
        /// Do not build this yourself. It is a part of `next` and of `news`.
        may after: Bookmark,
        /// How many on one page? Without it, 20.
        may limit: Limit,
    }
}

/// Where does somebody want to go on?
#[derive(Debug, Clone, Copy)]
pub struct Place {
    pub after: Option<Bookmark>,
}

promise! {
    /// Where do you want to go on?
    pub question Since for Place {
        /// Do not build this yourself. It is a part of `news`.
        may after: Bookmark,
    }
}

promise! {
    /// Something that was left in a car.
    pub answer Thing {
        /// Its number. It is a text, because nobody should calculate with it.
        must number: String,
        /// What kind of thing is it? One day, there will be more kinds than today.
        must kind: Word,
        /// What is it, in the words of whoever has found it?
        must what: String,
        /// The day on which we found it.
        must found_on: Date,
        /// What does it cost to bring it home?
        must price: Price,
    }
}

promise! {
    /// Money.
    pub answer Price {
        /// In the smallest unit, so 720 are 7.20 euros.
        must amount: u32,
        /// Three letters, such as EUR.
        must currency: String,
    }
}

promise! {
    /// One page of things.
    pub answer Things {
        /// The things, and the oldest one comes first.
        must things: Vec<Thing>,
        /// The address of the next page. On the last page, it is `null`.
        may next: String,
        /// Listen here if you want to know what we find from now on. Nothing falls in between.
        must news: String,
    }
}

promise! {
    /// Something that is going home.
    pub answer Delivery {
        /// The number of the thing.
        must thing: String,
        /// How far is it? First `asked`, and then `on_its_way`. One day, there may be more words.
        must state: String,
        /// What does it cost?
        must price: Price,
        /// Where will the courier ring? If we do not know it any more, he calls you.
        may ring: String,
        /// The floor. If you have not said it, it is `null`, and the courier asks at the door.
        may floor: i32,
    }
}

answers! {
    /// What becomes of a wish.
    pub enum Put(Delivery) {
        New => 201 "You are the first one who asks, and a courier has it",
        Before => 200 "You have asked before, and a courier has it",
        Working => 202 "We are still working on it. Ask again at the same address",
    }
}

refusals! {
    /// Nobody whom we know.
    pub Stranger for counter::Stranger {
        counter::Stranger => 401,
    }
}

refusals! {
    /// Nothing here.
    pub Nothing for counter::Nothing {
        counter::Nothing => 404,
    }
}

/// We know the address, but nobody can do this there.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Method;

impl Method {
    const fn why(self) -> Why {
        Why { word: "not-possible", title: "This is not possible here" }
    }
}

refusals! {
    /// Not here.
    pub NotPossible for Method {
        Method => 405,
    }
}

refusals! {
    /// Why we cannot bring it home.
    pub NotBrought for counter::NotBrought {
        counter::NotBrought::Nothing => 404,
        counter::NotBrought::Courier => 409,
        counter::NotBrought::NotStored => 500,
        counter::NotBrought::Full => 503,
    }
}

/// One of our words, and one day, there may be a new one. So the paper only gives examples.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
#[serde(transparent)]
pub struct Word(pub &'static str);

impl Shape for Word {
    fn shape(_: &mut Names) -> Value {
        [("type", Value::from("string")), ("examples", Kind::WORDS.into())].into_iter().collect()
    }
}

/// Such as 2026-12-12.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
#[serde(transparent)]
pub struct Date(pub String);

impl Shape for Date {
    fn shape(_: &mut Names) -> Value {
        [("type", "string"), ("format", "date")].into_iter().collect()
    }
}

impl From<Cents> for Price {
    fn from(Cents(amount): Cents) -> Self {
        Self { amount, currency: "EUR".to_owned() }
    }
}

impl From<Item> for Thing {
    fn from(Item { thing, kind, what, day, cents }: Item) -> Self {
        let (number, kind) = (thing.0.to_string(), Word(kind.word()));
        Self { number, kind, what, found_on: Date(counter::date(day)), price: cents.into() }
    }
}

impl Things {
    /// The addresses for the next question belong in the answer. So nobody has to build them.
    pub fn of(page: Page, search: &counter::Search) -> Self {
        let Page { items, seen, more } = page;
        let kind = search.kind.map(|kind| format!("&kind={}", kind.word())).unwrap_or_default();
        let limit = search.limit.map(|limit| format!("&limit={limit}")).unwrap_or_default();
        Self {
            things: items.into_iter().map(Thing::from).collect(),
            next: more.then(|| format!("/v1/things?after={seen}{kind}{limit}")),
            news: format!("/v1/news?after={seen}"),
        }
    }
}

impl From<counter::Delivery> for Delivery {
    fn from(delivery: counter::Delivery) -> Self {
        let counter::Delivery { thing, state, cents, order } = delivery;
        let state = match state {
            counter::State::Asked => "asked",
            counter::State::OnItsWay => "on_its_way",
        };
        let floor = order.as_ref().and_then(|order| order.floor);
        Self {
            thing: thing.0.to_string(),
            state: state.to_owned(),
            price: cents.into(),
            ring: order.map(|order| order.ring.name().to_owned()),
            floor: floor.map(|floor| floor.number().into()),
        }
    }
}

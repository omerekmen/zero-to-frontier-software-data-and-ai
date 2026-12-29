//! From our words into the numbers of the promise, and back.

use counter::{Item, Kind};
use proto::{Delivery, Price, State, Thing};
use rules::Given;
use words::Cents;

/// Every kind has its number. If there is a new kind, this does not compile until it has one.
fn number(kind: Kind) -> proto::Kind {
    match kind {
        Kind::Umbrella => proto::Kind::Umbrella,
        Kind::Wallet => proto::Kind::Wallet,
        Kind::Phone => proto::Kind::Phone,
        Kind::Keys => proto::Kind::Keys,
        Kind::Clothes => proto::Kind::Clothes,
        Kind::Other => proto::Kind::Other,
    }
}

/// The word for a number. 0 means that nobody has said anything. But a number that we do not know
/// comes from somebody who is newer than we are. So we may not act as if he had said nothing.
pub fn word(kind: i32) -> Option<Given<'static>> {
    if kind == i32::from(proto::Kind::Unspecified) {
        return None;
    }
    let known = Kind::ALL.into_iter().find(|&known| i32::from(number(known)) == kind);
    Some(Given::Text(known.map_or("?", Kind::word)))
}

fn price(Cents(amount): Cents) -> Option<Price> {
    Some(Price { amount, currency: "EUR".to_owned() })
}

pub fn thing(Item { thing, kind, what, day, cents }: Item) -> Thing {
    let (number, kind) = (thing.0.to_string(), number(kind).into());
    Thing { number, kind, what, found_on: counter::date(day), price: price(cents) }
}

pub fn delivery(delivery: counter::Delivery) -> Delivery {
    let counter::Delivery { thing, state, cents, order } = delivery;
    let state = match state {
        counter::State::Asked => State::Asked,
        counter::State::OnItsWay => State::OnItsWay,
    };
    let floor = order.as_ref().and_then(|order| order.floor);
    Delivery {
        thing: thing.0.to_string(),
        state: state.into(),
        price: price(cents),
        ring: order.map(|order| order.ring.name().to_owned()),
        floor: floor.map(|floor| floor.number().into()),
    }
}

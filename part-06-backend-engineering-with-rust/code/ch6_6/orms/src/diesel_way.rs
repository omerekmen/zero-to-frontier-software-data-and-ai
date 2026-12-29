//! Diesel: a question is a value of Rust. The tables stand in the program, and the compiler knows
//! them.

use diesel::prelude::*;
use diesel_async::{AsyncConnection, AsyncPgConnection, RunQueryDsl};
use time::Date;

/// The tables, as `diesel print-schema` writes them down.
pub mod tables {
    #![allow(missing_docs)]
    diesel::table! {
        guests (guest) {
            guest -> Integer,
            badge -> Text,
            metres -> Integer,
        }
    }
    diesel::table! {
        rides (ride) {
            ride -> Integer,
            guest -> Integer,
            day -> Date,
            district -> Text,
        }
    }
    diesel::table! {
        things (thing) {
            thing -> Integer,
            ride -> Integer,
            day -> Date,
            what -> Text,
        }
    }
    diesel::table! {
        deliveries (thing) {
            thing -> Integer,
            day -> Date,
            ring -> Text,
            floor -> Nullable<Integer>,
            cents -> Integer,
            courier -> Nullable<Text>,
        }
    }
    diesel::joinable!(rides -> guests (guest));
    diesel::joinable!(things -> rides (ride));
    diesel::joinable!(deliveries -> things (thing));
    diesel::allow_tables_to_appear_in_same_query!(guests, rides, things, deliveries);
}

use tables::{deliveries, guests, rides, things};

/// Something that was left in a car.
#[derive(Debug, Queryable, Selectable)]
#[diesel(table_name = things)]
pub struct Thing {
    /// Its number.
    pub thing: i32,
    /// What is it?
    pub what: String,
    /// When did we find it?
    pub day: Date,
}

/// How far is it to her door?
pub async fn metres(line: &mut AsyncPgConnection, badge: &str) -> QueryResult<Option<i32>> {
    let hers = guests::table.filter(guests::badge.eq(badge)).select(guests::metres);
    hers.first(line).await.optional()
}

/// Somebody moves. The transaction is a function, and it ends when the function ends.
pub async fn moves(line: &mut AsyncPgConnection, guest: i32, metres: i32) -> QueryResult<()> {
    line.transaction(async |line| {
        let hers = guests::table.find(guest);
        diesel::update(hers).set(guests::metres.eq(metres)).execute(line).await?;
        Ok(())
    })
    .await
}

/// One question for the list, and one for each thing.
pub async fn year(
    line: &mut AsyncPgConnection,
    guest: i32,
) -> QueryResult<Vec<(Thing, Option<String>)>> {
    let mine = things::table.inner_join(rides::table).filter(rides::guest.eq(guest));
    let mine = mine.order(things::thing).select(Thing::as_select()).load(line).await?;
    let mut year = vec![];
    for thing in mine {
        let ring = deliveries::table.find(thing.thing).select(deliveries::ring);
        let ring = ring.first(line).await.optional()?;
        year.push((thing, ring));
    }
    Ok(year)
}

/// The database puts it together. That the bell can be missing, the compiler knows by itself.
pub async fn better_year(
    line: &mut AsyncPgConnection,
    guest: i32,
) -> QueryResult<Vec<(Thing, Option<String>)>> {
    things::table
        .inner_join(rides::table)
        .left_join(deliveries::table)
        .filter(rides::guest.eq(guest))
        .order(things::thing)
        .select((Thing::as_select(), deliveries::ring.nullable()))
        .load(line)
        .await
}

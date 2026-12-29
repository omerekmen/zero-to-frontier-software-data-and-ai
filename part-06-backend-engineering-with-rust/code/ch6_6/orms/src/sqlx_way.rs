//! sqlx: we write SQL, and it brings rows.

use sqlx::{Error, PgPool, query, query_as, query_scalar};
use time::Date;

/// One row of the year, and it is flat.
#[derive(Debug, sqlx::FromRow)]
pub struct Row {
    /// Its number.
    pub thing: i32,
    /// What is it?
    pub what: String,
    /// When did we find it?
    pub day: Date,
    /// The bell. If nobody has asked for it, nothing stands here.
    pub ring: Option<String>,
}

/// How far is it to her door?
pub async fn metres(lines: &PgPool, badge: &str) -> Result<Option<i32>, Error> {
    let question = query_scalar("SELECT metres FROM guests WHERE badge = $1");
    question.bind(badge).fetch_optional(lines).await
}

/// Somebody moves. The transaction is a thing in our hand, and `commit` takes it away.
pub async fn moves(lines: &PgPool, guest: i32, metres: i32) -> Result<(), Error> {
    let mut work = lines.begin().await?;
    let change = query("UPDATE guests SET metres = $2 WHERE guest = $1");
    change.bind(guest).bind(metres).execute(&mut *work).await?;
    work.commit().await
}

const MINE: &str =
    "SELECT thing, what, things.day, NULL AS ring FROM rides JOIN things USING (ride)
                    WHERE guest = $1 ORDER BY thing";

/// One question for the list, and one for each thing.
pub async fn year(lines: &PgPool, guest: i32) -> Result<Vec<Row>, Error> {
    let mut year: Vec<Row> = query_as(MINE).bind(guest).fetch_all(lines).await?;
    for row in &mut year {
        let ring = query_scalar("SELECT ring FROM deliveries WHERE thing = $1");
        row.ring = ring.bind(row.thing).fetch_optional(lines).await?;
    }
    Ok(year)
}

/// The database puts it together.
pub async fn better_year(lines: &PgPool, guest: i32) -> Result<Vec<Row>, Error> {
    let question = "SELECT thing, what, things.day, ring
                    FROM rides JOIN things USING (ride) LEFT JOIN deliveries USING (thing)
                    WHERE guest = $1 ORDER BY thing";
    query_as(question).bind(guest).fetch_all(lines).await
}

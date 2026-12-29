//! tokio-postgres: only a line, and nothing else. It is the driver below `diesel-async`.

use tokio_postgres::types::Type;
use tokio_postgres::{Client, Error};

/// How far is it to her door? The database has to understand the question anew, and we have to wait
/// for this, before we can send the badge.
pub async fn metres(line: &Client, badge: &str) -> Result<Option<i32>, Error> {
    let row = line.query_opt("SELECT metres FROM guests WHERE badge = $1", &[&badge]).await?;
    Ok(row.map(|row| row.get(0)))
}

/// The same, but we say at once that the badge is a text.
pub async fn metres_at_once(line: &Client, badge: &str) -> Result<Option<i32>, Error> {
    let question = "SELECT metres FROM guests WHERE badge = $1";
    let row = line.query_typed(question, &[(&badge, Type::TEXT)]).await?.pop();
    Ok(row.map(|row| row.get(0)))
}

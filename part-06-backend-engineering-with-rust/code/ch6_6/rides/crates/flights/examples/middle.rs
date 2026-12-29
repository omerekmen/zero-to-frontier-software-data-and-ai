//! Somebody says `BEGIN` by hand, writes something, and goes away without a word. Does the next guest
//! get a line that is in the middle of something?

use flights::{address, folder};
use line::{Line, Place};
use lines::Lines;
use sqlx::postgres::PgPoolOptions;
use sqlx::{query, query_scalar};
use std::time::Duration;
use tokio::time::sleep;

const MOVE: &str = "UPDATE guests SET metres = 1 WHERE guest = 1";
const LOOK: &str = "SELECT metres FROM guests WHERE guest = 1";

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let place = Place::Folder(folder()?);
    let patience = Duration::from_secs(1);

    let box_by_hand = Lines::new(place.clone(), 1);
    let mut line = box_by_hand.take(patience)?;
    line.ask("BEGIN", &[])?;
    line.ask(MOVE, &[])?;
    drop(line);
    let next = box_by_hand.take(patience)?.ask(LOOK, &[])?;
    println!("our box: the next one sees {:?}", next[0][0]);

    let lines = PgPoolOptions::new().max_connections(1).connect(&address(&place)).await?;
    let mut line = lines.acquire().await?;
    query("BEGIN").execute(&mut *line).await?;
    query(MOVE).execute(&mut *line).await?;
    drop(line);
    sleep(Duration::from_millis(50)).await;
    let next: i32 = query_scalar(LOOK).fetch_one(&lines).await?;
    println!("sqlx, BEGIN by hand: the next one sees {next}");
    lines.close().await;

    let lines = PgPoolOptions::new().max_connections(1).connect(&address(&place)).await?;
    let mut work = lines.begin().await?;
    query(MOVE).execute(&mut *work).await?;
    drop(work);
    let next: i32 = query_scalar(LOOK).fetch_one(&lines).await?;
    println!("sqlx, begin(): the next one sees {next}");
    let mut others = Line::open(&place)?;
    println!("and everybody else has always seen {:?}", others.ask(LOOK, &[])?[0][0]);
    Ok(())
}

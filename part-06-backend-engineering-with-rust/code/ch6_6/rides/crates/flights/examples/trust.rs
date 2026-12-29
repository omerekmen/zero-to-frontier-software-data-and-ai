//! Is the line still alive? One can ask it before every question, or never, or only sometimes.
//!
//! First we count the flights. Then somebody cuts all ten lines, as when a database is opened anew,
//! and thirty guests ask one after the other. How many of them get an error?

use flights::{address, folder};
use line::Place;
use sqlx::postgres::{PgPool, PgPoolOptions};
use sqlx::{Connection, query, query_scalar};
use std::time::Duration;
use tokio::time::sleep;
use tower::Tower;

const LINES: u32 = 10;
const ROUNDS: u64 = 100;

async fn door(lines: &PgPool) -> Result<i32, sqlx::Error> {
    query_scalar("SELECT metres FROM guests WHERE badge = $1").bind("ana-17").fetch_one(lines).await
}

/// Takes all lines at once, so that the box is full afterwards.
async fn fill(lines: &PgPool) -> Result<(), sqlx::Error> {
    let mut hand = vec![];
    for _ in 0..LINES {
        hand.push(lines.acquire().await?);
    }
    for line in &mut hand {
        let _: i32 = query_scalar("SELECT metres FROM guests WHERE badge = $1")
            .bind("ana-17")
            .fetch_one(&mut **line)
            .await?;
    }
    Ok(())
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let tower = Tower::open(&folder()?, Duration::ZERO)?;
    let far = address(&Place::Port(tower.port()));
    let near = address(&Place::Folder(folder()?));
    let options = || PgPoolOptions::new().max_connections(LINES);
    let sometimes = options().test_before_acquire(false).before_acquire(|line, about| {
        Box::pin(async move {
            if about.idle_for > Duration::from_millis(500) {
                line.ping().await?; // it has slept for a while, so we ask it first
            }
            Ok(true)
        })
    });
    println!("{:38}{:>8}{:>26}", "do we ask the line first?", "flights", "errors after the cut");
    for (name, options) in [
        ("before every question (this is usual)", options()),
        ("if it has slept for half a second", sometimes),
        ("never", options().test_before_acquire(false)),
    ] {
        let lines = options.connect(&far).await?;
        fill(&lines).await?;
        sleep(Duration::from_millis(100)).await;
        let _ = tower.count();
        for _ in 0..ROUNDS {
            door(&lines).await?;
            sleep(Duration::from_millis(1)).await;
        }
        let flights = tower.count().flights / ROUNDS;
        let mut errors = vec![];
        for wait in [0, 1_000] {
            fill(&lines).await?;
            sleep(Duration::from_millis(100)).await;
            let mut knife = sqlx::PgConnection::connect(&near).await?;
            let cut = "SELECT pg_terminate_backend(pid) FROM pg_stat_activity
                       WHERE backend_type = 'client backend' AND pid <> pg_backend_pid()";
            query(cut).execute(&mut knife).await?;
            sleep(Duration::from_millis(100 + wait)).await;
            let mut count = 0;
            for _ in 0..30 {
                count += u32::from(door(&lines).await.is_err());
            }
            errors.push(format!("{count} of 30"));
        }
        println!("{name:38}{flights:>8}{:>26}", errors.join(", later "));
        lines.close().await;
    }
    Ok(())
}

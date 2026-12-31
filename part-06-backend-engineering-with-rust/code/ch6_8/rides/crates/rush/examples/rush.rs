//! January 1, eleven o'clock. The whole town looks for its gloves, and everybody opens the same
//! page: what lies on the shelf, and in which district? How often does somebody have to ask the
//! shelf, and how long does everybody wait?

use board::Board;
use rush::{board, shelf, since};
use sqlx::PgPool;
use sqlx::postgres::PgPoolOptions;
use std::error::Error;
use std::hash::{BuildHasher, RandomState};
use std::sync::Arc;
use std::time::{Duration, Instant};
use tokio::task::JoinSet;
use tokio::time::{sleep_until, timeout};
use town::{QUESTION, Town};

const HOUSES: usize = 2;
const LINES: u32 = 10; // for each house, as in chapter 6.6
const PATIENCE: Duration = Duration::from_millis(300); // for a line
const HANGS_UP: Duration = Duration::from_secs(2); // whoever has waited so long
const VISITORS: f64 = 200.0; // a second
const MORNING: f64 = 20.0; // seconds
const FRESH: Duration = Duration::from_secs(4);
const USABLE: Duration = Duration::from_mins(10);

#[derive(Clone, Copy)]
enum Way {
    Nothing,
    Note,
    Slip,
    Town,
}

#[derive(Clone)]
struct House {
    lines: PgPool,
    board: Board,
    town: Arc<Town>,
}

impl House {
    async fn page(self, way: Way) -> bool {
        let Self { lines, board, town } = self;
        let ask = || sqlx::query_scalar::<_, String>(QUESTION).bind(since()).fetch_one(&lines);
        match way {
            Way::Nothing => ask().await.is_ok(),
            Way::Note => board.simply("town", FRESH, ask).await.is_ok(),
            Way::Slip => board.exactly("town", FRESH, ask).await.is_ok(),
            Way::Town => town.page().await.is_ok(),
        }
    }
}

/// How long did somebody wait, and did he get his page?
type Visit = (Duration, bool);

async fn morning(way: Way, cost: &str) -> Result<(Vec<Visit>, i64), Box<dyn Error>> {
    let place = format!("{}&options=-c%20random_page_cost%3D{cost}", shelf()?);
    let mut houses = vec![];
    for _ in 0..HOUSES {
        let lines = PgPoolOptions::new().max_connections(LINES).min_connections(LINES);
        let lines = lines.acquire_timeout(PATIENCE).connect(&place).await?;
        let board = Board::at(&format!("redis+unix://{}", board()?.display()))?;
        let town = Town::new(lines.clone(), board.clone(), since(), (FRESH, USABLE));
        houses.push(House { lines, board, town: Arc::new(town) });
    }
    houses[0].board.wipe("town").await;
    houses[0].clone().page(way).await; // the first one in the morning
    let lines = &houses[0].lines;
    sqlx::query("CREATE EXTENSION IF NOT EXISTS pg_stat_statements").execute(lines).await?;
    sqlx::query("SELECT pg_stat_statements_reset()").execute(lines).await?;

    let (dice, begin) = (RandomState::new(), Instant::now());
    let (mut guests, mut at, mut n) = (JoinSet::new(), 0.0, 0_u32);
    while at < MORNING {
        sleep_until((begin + Duration::from_secs_f64(at)).into()).await;
        let house = houses[n as usize % HOUSES].clone();
        guests.spawn(async move {
            let came = Instant::now();
            let page = timeout(HANGS_UP, house.page(way)).await;
            (came.elapsed(), page == Ok(true))
        });
        n += 1;
        let chance = f64::from(u32::try_from(dice.hash_one(n) >> 32)?) / f64::from(u32::MAX);
        at -= (1.0 - chance).max(1e-9).ln() / VISITORS; // they come by chance
    }
    let visits = guests.join_all().await;
    let asked = "SELECT coalesce(sum(calls), 0)::bigint FROM pg_stat_statements
                 WHERE query LIKE '%json_agg(row%' AND query NOT LIKE '%pg_stat%'";
    Ok((visits, sqlx::query_scalar(asked).fetch_one(lines).await?))
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    println!(
        "{VISITORS} visitors a second for {MORNING} seconds, {HOUSES} houses with {LINES} lines each,"
    );
    println!("and a note is fresh for {} seconds", FRESH.as_secs());
    for (cost, name) in [("4", "as PostgreSQL finds it alone"), ("1.1", "with the better way")] {
        println!(
            "\n{name:38}{:>10}{:>10}{:>14}{:>12}{:>10}",
            "visitors", "no page", "shelf asked", "99 of 100", "longest"
        );
        for (way, name) in [
            (Way::Nothing, "nobody remembers anything"),
            (Way::Note, "a note, and whoever finds none goes"),
            (Way::Slip, "a note and a slip: one goes"),
            (Way::Town, "the old page is better than none"),
        ] {
            let (mut visits, asked) = morning(way, cost).await?;
            visits.sort_unstable();
            let ms = |visit: Option<&Visit>| visit.map_or(0.0, |visit| visit.0.as_secs_f64() * 1e3);
            let none = visits.iter().filter(|visit| !visit.1).count();
            println!(
                "{name:38}{:>10}{none:>10}{asked:>14}{:>12.0}{:>10.0}",
                visits.len(),
                ms(visits.get(visits.len() * 99 / 100)),
                ms(visits.last())
            );
        }
    }
    Ok(())
}

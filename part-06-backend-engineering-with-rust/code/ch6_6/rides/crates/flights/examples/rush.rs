//! Black Friday. For some seconds, more guests come than the database can serve. How long does each
//! of them wait, if we let everybody wait, and if we send somebody home after a while?

use flights::{address, folder};
use line::Place;
use sqlx::postgres::PgPoolOptions;
use std::error::Error;
use std::time::{Duration, Instant};
use tokio::task::JoinSet;
use tokio::time::sleep_until;

const LINES: u32 = 4;
/// The rush begins after two seconds, and it takes three.
const RUSH: std::ops::Range<f64> = 2.0..5.0;
const EVENING: f64 = 10.0;
const QUESTION: &str = "SELECT count(*) FROM rides JOIN things USING (ride) WHERE guest = 9";

/// How long has somebody waited, and has he got his answer?
type Visit = (f64, Duration, bool);

async fn evening(
    place: &Place,
    patience: Duration,
    rate: f64,
) -> Result<Vec<Visit>, Box<dyn Error>> {
    let lines = PgPoolOptions::new().max_connections(LINES).min_connections(LINES);
    let lines = lines.acquire_timeout(patience).connect(&address(place)).await?;
    let mut hands = vec![];
    for _ in 0..LINES {
        hands.push(lines.acquire().await?);
    }
    drop(hands);
    let (begin, mut guests, mut at) = (Instant::now(), JoinSet::new(), 0.0);
    while at < EVENING {
        sleep_until((begin + Duration::from_secs_f64(at)).into()).await;
        let lines = lines.clone();
        guests.spawn(async move {
            let came = Instant::now();
            let answer = sqlx::query_scalar::<_, i64>(QUESTION).fetch_one(&lines).await;
            (at, came.elapsed(), answer.is_ok())
        });
        at += 1.0 / (if RUSH.contains(&at) { 1.6 * rate } else { 0.4 * rate });
    }
    Ok(guests.join_all().await)
}

/// So many answers a second, if everybody asks as fast as he can.
async fn most(place: &Place) -> Result<f64, Box<dyn Error>> {
    let lines = PgPoolOptions::new().max_connections(LINES).connect(&address(place)).await?;
    let (begin, mut guests) = (Instant::now(), JoinSet::new());
    for _ in 0..LINES {
        let lines = lines.clone();
        guests.spawn(async move {
            let mut n = 0;
            while begin.elapsed() < Duration::from_secs(3) {
                let answer = sqlx::query_scalar::<_, i64>(QUESTION).fetch_one(&lines).await;
                n += u32::from(answer.is_ok());
            }
            n
        });
    }
    let answers: u32 = guests.join_all().await.into_iter().sum();
    Ok(f64::from(answers) / begin.elapsed().as_secs_f64())
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let place = Place::Folder(folder()?);
    let rate = most(&place).await?;
    println!(
        "{LINES} lines can give {rate:.0} answers a second. In the rush, {:.0} guests come.",
        1.6 * rate
    );
    println!("\nthe longest wait of all guests who came in each half of a second, in ms");
    print!("{:<28}", "came at");
    for half in 0..20 {
        print!("{:>6.1}", f64::from(half) / 2.0);
    }
    println!();
    let mut books = vec![];
    for (name, patience) in [("everybody may wait", 30_000), ("nobody more than 300 ms", 300)] {
        let visits = evening(&place, Duration::from_millis(patience), rate).await?;
        print!("{name:<28}");
        for half in 0..20 {
            let here = f64::from(half) / 2.0..f64::from(half + 1) / 2.0;
            let waits = visits.iter().filter(|visit| here.contains(&visit.0)).map(|visit| visit.1);
            print!("{:>6.0}", waits.max().unwrap_or_default().as_secs_f64() * 1e3);
        }
        println!();
        books.push((name, visits));
    }
    println!(
        "\n{:<28}{:>8}{:>20}{:>12}{:>12}",
        "", "guests", "answers in 500 ms", "later", "sent home"
    );
    for (name, visits) in books {
        let quick = |visit: &&Visit| visit.2 && visit.1 < Duration::from_millis(500);
        let quick = visits.iter().filter(quick).count();
        let home = visits.iter().filter(|visit| !visit.2).count();
        let later = visits.len() - quick - home;
        println!("{name:<28}{:>8}{quick:>20}{later:>12}{home:>12}", visits.len());
    }
    Ok(())
}

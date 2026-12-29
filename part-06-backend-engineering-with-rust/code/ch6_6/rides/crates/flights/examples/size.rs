//! How many lines should be in the box? Two hundred guests want something all the time. First, the
//! database stands next to us, and then, every flight takes one millisecond more.

use flights::{folder, middle, shelf_at};
use line::Place;
use shelf::{Fault, Shelf};
use std::error::Error;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::time::{Duration, Instant};
use tokio::task::JoinSet;
use tokio::time::sleep;
use tower::Tower;

const GUESTS: i32 = 200;
const SIZES: [u32; 9] = [1, 2, 4, 8, 16, 32, 64, 128, 256];
const TIME: Duration = Duration::from_secs(3);
/// Small enough that a line is mostly on its way.
const QUESTION: &str =
    "SELECT count(*) FROM rides JOIN things USING (ride) WHERE guest = $1 AND ride > $2";

/// So many answers a second, and how long does a question stay in the database?
async fn full_house(shelf: &Shelf) -> Result<(f64, f64), Box<dyn Error>> {
    let (closing, mut guests) = (Arc::new(AtomicBool::new(false)), JoinSet::new());
    for guest in 1..=GUESTS {
        let (shelf, closing) = (shelf.clone(), Arc::clone(&closing));
        guests.spawn(async move {
            let mut worked = vec![];
            while !closing.load(Relaxed) {
                let Ok(mut line) = shelf.lines().acquire().await else { continue };
                let begin = Instant::now();
                let question = sqlx::query_scalar::<_, i64>(QUESTION).bind(guest + 100).bind(0);
                question.fetch_one(&mut *line).await?;
                worked.push(begin.elapsed());
            }
            Ok::<_, Fault>(worked)
        });
    }
    sleep(TIME).await;
    closing.store(true, Relaxed);
    let mut worked = vec![];
    while let Some(guest) = guests.join_next().await {
        worked.extend(guest??);
    }
    Ok((worked.len() as f64 / TIME.as_secs_f64(), middle(worked)))
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let folder = folder()?;
    let tower = Tower::open(&folder, Duration::from_millis(1))?;
    let (near, far) = (Place::Folder(folder), Place::Port(tower.port()));
    println!("{GUESTS} guests who always want something\n");
    println!("         the database is next to us        one millisecond away");
    println!("lines  answers a second  ms for each  answers a second  ms for each");
    for size in SIZES {
        print!("{size:>5}");
        for place in [&near, &far] {
            let shelf = shelf_at(place, size).await?;
            let (answers, worked) = full_house(&shelf).await?;
            print!("{answers:>18.0}{worked:>13.2}");
            shelf.lines().close().await;
        }
        println!();
    }
    Ok(())
}

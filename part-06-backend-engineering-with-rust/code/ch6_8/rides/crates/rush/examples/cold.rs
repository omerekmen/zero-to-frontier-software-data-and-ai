//! After five seconds, the board falls. After ten seconds, it stands there again, but it is empty.
//! Does the house stand up again, too?

use board::Board;
use rush::{board, shelf, since};
use sqlx::PgPool;
use sqlx::postgres::PgPoolOptions;
use std::error::Error;
use std::ops::Range;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::{Duration, Instant};
use std::{env, fs, io, process};
use tokio::io::copy_bidirectional;
use tokio::net::{UnixListener, UnixStream};
use tokio::task::{JoinHandle, JoinSet};
use tokio::time::{sleep, sleep_until, timeout};
use town::{QUESTION, Town};

const VISITORS: u32 = 1_000; // a second
const MORNING: u32 = 20; // seconds
const FALLEN: Range<u32> = 5..10;
const HANGS_UP: Duration = Duration::from_secs(2);
const LONG: (Duration, Duration) = (Duration::from_mins(10), Duration::from_hours(1));

#[derive(Clone)]
struct House {
    lines: PgPool,
    board: Board,
    town: Arc<Town>,
    way: Way,
}

#[derive(Clone, Copy)]
enum Way {
    /// If a visitor hangs up, his walk ends as well.
    Alone,
    /// His walk goes on, so that there is a note for the next one.
    ToTheEnd,
    /// One goes for all.
    Together,
}

impl House {
    async fn page(self) -> bool {
        let Self { lines, board, town, way } = self;
        let walk = async move {
            let ask = || sqlx::query_scalar::<_, String>(QUESTION).bind(since()).fetch_one(&lines);
            board.simply("town", LONG.0, ask).await.is_ok()
        };
        match way {
            Way::Alone => walk.await,
            Way::ToTheEnd => tokio::spawn(walk).await.unwrap_or(false),
            Way::Together => town.page().await.is_ok(),
        }
    }
}

/// A door in front of the board. If we stop this task, all lines are cut, and nobody gets through.
fn open(door: &Path, board: PathBuf) -> io::Result<JoinHandle<()>> {
    let door = UnixListener::bind(door)?;
    Ok(tokio::spawn(async move {
        let mut lines = JoinSet::new();
        while let Ok((mut house, _)) = door.accept().await {
            let Ok(mut redis) = UnixStream::connect(&board).await else { return };
            lines.spawn(async move { copy_bidirectional(&mut house, &mut redis).await });
        }
    }))
}

/// For every second: so many of a hundred visitors got their page.
async fn morning(
    (most, wait): (u32, Duration),
    patience: Duration,
    way: Way,
) -> Result<Vec<u32>, Box<dyn Error>> {
    let lines = PgPoolOptions::new().max_connections(most).min_connections(most);
    let lines = lines.acquire_timeout(wait).connect(&shelf()?).await?;
    sleep(Duration::from_secs(2)).await; // until all of them are open
    let door = env::temp_dir().join(format!("door-{}", process::id()));
    let mut everybody = open(&door, board()?)?;
    let real = Board::at(&format!("redis+unix://{}", board()?.display()))?;
    real.wipe("town").await;
    let board = Board::at(&format!("redis+unix://{}", door.display()))?.patient(patience);
    let town = Arc::new(Town::new(lines.clone(), board.clone(), since(), LONG));
    let house = House { lines: lines.clone(), board: board.clone(), town, way };
    assert!(house.clone().page().await);

    let (begin, mut guests) = (Instant::now(), JoinSet::new());
    for n in 0..VISITORS * MORNING {
        let (at, second) = (f64::from(n) / f64::from(VISITORS), n / VISITORS);
        sleep_until((begin + Duration::from_secs_f64(at)).into()).await;
        if n == FALLEN.start * VISITORS {
            everybody.abort();
            fs::remove_file(&door)?;
            real.wipe("town").await;
        }
        if n == FALLEN.end * VISITORS {
            everybody = open(&door, self::board()?)?;
        }
        let house = house.clone();
        guests.spawn(async move { (second, timeout(HANGS_UP, house.page()).await == Ok(true)) });
    }
    let mut happy = vec![0; MORNING as usize];
    for (second, page) in guests.join_all().await {
        happy[second as usize] += u32::from(page);
    }
    everybody.abort();
    fs::remove_file(&door)?;
    tokio::spawn(async move { lines.close().await });
    Ok(happy.into_iter().map(|happy| (100 * happy + VISITORS / 2) / VISITORS).collect())
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    println!("{VISITORS} visitors a second. In the seconds 6 to 10, there is no board.\n");
    print!("{:32}", "of 100 visitors with a page");
    for second in 1..=MORNING {
        print!("{second:>4}");
    }
    println!();
    let (many, few) = ((100, Duration::from_mins(1)), (10, Duration::from_millis(300)));
    let [short, long] = [50, 1_000].map(Duration::from_millis);
    for (name, lines, patience, way) in [
        ("100 lines, and everybody waits", many, short, Way::Alone),
        ("every walk goes to its end", many, short, Way::ToTheEnd),
        ("and we wait for the board", many, long, Way::ToTheEnd),
        ("10 lines, for 300 ms", few, short, Way::Alone),
        ("and one goes for all", few, short, Way::Together),
    ] {
        print!("{name:32}");
        for happy in morning(lines, patience, way).await? {
            print!("{happy:>4}");
        }
        println!();
        sleep(Duration::from_secs(10)).await; // PostgreSQL still works for people who have gone
    }
    Ok(())
}

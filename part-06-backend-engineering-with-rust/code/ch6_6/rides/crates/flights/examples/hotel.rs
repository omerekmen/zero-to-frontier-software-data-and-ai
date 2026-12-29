//! The hotel wants to see its whole year: 148 things, and what has become of each of them.
//!
//! `hotel` counts the flights and the bytes. `hotel far` makes the way longer and longer.

use flights::{folder, middle, shelf_at};
use line::{Line, Place, Question};
use shelf::{Date, Fault, Shelf, Wanted};
use std::error::Error;
use std::time::{Duration, Instant};
use std::{env, thread};
use tokio::task::JoinSet;
use tower::Tower;
use words::{Guest, Thing};

const HOTEL: Guest = Guest(9);
const LINES: u32 = 10;
/// There and back, in microseconds: the next building, the next street, and at last another city.
const WAYS: [u64; 5] = [500, 1_000, 2_000, 5_000, 10_000];

type Answer = Result<usize, Box<dyn Error>>;

/// Clara's way. Both functions are there already, and each of them is quick.
async fn one_after_the_other(shelf: &Shelf) -> Answer {
    let mut asked = 0;
    for lying in shelf.mine(HOTEL, Thing(0), new_year(), &Wanted::default(), 1_000).await? {
        let thing = Thing(lying.thing.cast_unsigned());
        if shelf.delivery(HOTEL, thing).await?.is_some() {
            asked += 1;
        }
    }
    Ok(asked)
}

/// The same questions, but everybody goes at once, as far as there are lines.
async fn all_together(shelf: &Shelf) -> Answer {
    let mut people = JoinSet::new();
    for lying in shelf.mine(HOTEL, Thing(0), new_year(), &Wanted::default(), 1_000).await? {
        let (shelf, thing) = (shelf.clone(), Thing(lying.thing.cast_unsigned()));
        people.spawn(async move { shelf.delivery(HOTEL, thing).await });
    }
    let mut asked = 0;
    while let Some(delivery) = people.join_next().await {
        asked += usize::from(delivery??.is_some());
    }
    Ok(asked)
}

/// First collect all numbers, and then ask once.
async fn two_questions(shelf: &Shelf) -> Answer {
    let mine = shelf.mine(HOTEL, Thing(0), new_year(), &Wanted::default(), 1_000).await?;
    let numbers: Vec<i32> = mine.iter().map(|lying| lying.thing).collect();
    Ok(shelf.deliveries(HOTEL, &numbers).await?.len())
}

/// The database puts it together.
async fn one_question(shelf: &Shelf) -> Answer {
    let year = shelf.whole_year(HOTEL).await?;
    Ok(year.iter().filter(|(_, delivery)| delivery.is_some()).count())
}

const MINE: &str = "SELECT thing, what, things.day FROM rides JOIN things USING (ride)
                    WHERE guest = $1 ORDER BY thing";
const ONE: &str = "SELECT ring, floor, cents, courier FROM deliveries WHERE thing = $1";

/// Clara's 149 questions, but nobody waits for the first answer before he asks the second one.
fn two_flights(line: &mut Line) -> Answer {
    let mine = line.ask(MINE, &["9"])?;
    let numbers: Vec<[&str; 1]> =
        mine.iter().filter_map(|row| Some([row.first()?.as_deref()?])).collect();
    let questions: Vec<Question<'_>> = numbers.iter().map(|number| (ONE, &number[..])).collect();
    Ok(line.ask_all(&questions)?.iter().filter(|rows| !rows.is_empty()).count())
}

/// The smallest question that there is. The answer is a row without columns.
fn nothing(line: &mut Line) -> Answer {
    line.ask("SELECT", &[])?;
    Ok(70)
}

fn new_year() -> Date {
    Date::from_ordinal_date(2025, 365).unwrap_or(Date::MIN)
}

/// One way to ask, for some rounds. In the first round, everything is new, so it does not count.
/// If somebody gets no line in time, there is no page.
macro_rules! rounds {
    ($rounds:expr, $ask:expr) => {{
        let mut times = vec![];
        for _ in 0..=$rounds {
            let begin = Instant::now();
            match $ask {
                Ok(asked) => assert_eq!(asked, 70),
                Err(why) if why.is::<Fault>() => {
                    times.clear();
                    break;
                }
                Err(why) => return Err(why),
            }
            times.push(begin.elapsed());
        }
        thread::sleep(Duration::from_millis(100)); // until every line is back in its box
        middle(times.split_off(times.len().min(1)))
    }};
}

const NAMES: [&str; 5] = [
    "one after the other",
    "all together, on ten lines",
    "one after the other, but in two flights",
    "two questions",
    "one question",
];

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let (folder, far) = (folder()?, env::args().any(|word| word == "far"));
    let mut table = vec![vec![]; NAMES.len()];
    let mut empty = vec![]; // how long does a flight take if nothing is on board?
    let near = Tower::open(&folder, Duration::ZERO)?;
    let mut places = vec![(Place::Folder(folder.clone()), None)];
    if far {
        for way in WAYS {
            let tower = Tower::open(&folder, Duration::from_micros(way))?;
            places.push((Place::Port(tower.port()), None));
        }
    } else {
        places.push((Place::Port(near.port()), Some(&near)));
    }
    for (place, tower) in places {
        let shelf = shelf_at(&place, LINES).await?;
        let mut line = Line::open(&place)?;
        let n = if far { 5 } else { 21 };
        empty.push(rounds!(101, nothing(&mut line)));
        for (which, row) in table.iter_mut().enumerate() {
            let _ = tower.map(Tower::count);
            let ms = match which {
                0 => rounds!(n, one_after_the_other(&shelf).await),
                1 => rounds!(n, all_together(&shelf).await),
                2 => rounds!(n, two_flights(&mut line)),
                3 => rounds!(n, two_questions(&shelf).await),
                _ => rounds!(n, one_question(&shelf).await),
            };
            match tower.map(Tower::count) {
                None => row.push(ms),
                Some(count) => {
                    let each = [count.flights, count.there, count.back].map(|all| all / (n + 1));
                    row.extend(each.map(|each| each as f64));
                }
            }
        }
    }
    if far {
        let ways: String = empty.iter().map(|way| format!("{way:>8.2}")).collect();
        println!("{:<42}{ways}", "one flight with nothing on board, in ms");
    } else {
        println!("{:<42}{:>8}{:>9}{:>8}{:>8}", "", "flights", "there", "back", "ms");
    }
    for (name, row) in NAMES.into_iter().zip(table) {
        if let [ms, flights, there, back] = row[..] {
            println!("{name:<42}{flights:>8.0}{there:>9.0}{back:>8.0}{ms:>8.1}");
        } else {
            let show = |ms: &f64| if ms.is_nan() { "no line".into() } else { format!("{ms:.1}") };
            let row: String = row.iter().map(|ms| format!("{:>8}", show(ms))).collect();
            println!("{name:<42}{row}");
        }
    }
    Ok(())
}

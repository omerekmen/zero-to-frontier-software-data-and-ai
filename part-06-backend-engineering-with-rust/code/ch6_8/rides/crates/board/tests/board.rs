//! These tests need a Redis, and `board.py` opens one. Without it, they only say that it is missing.

use board::Board;
use std::env;
use std::sync::Arc;
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::time::{Duration, Instant};
use tokio::task::JoinSet;
use tokio::time::sleep;

const MINUTE: Duration = Duration::from_mins(1);

fn here() -> Board {
    let door = env::var("BOARD").expect("please start this with board.py");
    Board::at(&format!("redis+unix://{door}")).expect("an address")
}

/// Somebody asks the shelf for this fact, and it takes a while.
async fn shelf(times: &AtomicU32, answer: &str, takes: u64) -> Result<String, ()> {
    times.fetch_add(1, Relaxed);
    sleep(Duration::from_millis(takes)).await;
    Ok(answer.to_owned())
}

#[tokio::test]
#[ignore = "needs a Redis"]
async fn five_hundred_ask_two_houses_and_one_goes() {
    let (houses, times, mut guests) =
        ([here(), here()], Arc::new(AtomicU32::new(0)), JoinSet::new());
    for n in 0..500 {
        let (house, times) = (houses[n % 2].clone(), Arc::clone(&times));
        guests.spawn(async move {
            house.exactly("all", MINUTE, async || shelf(&times, "9933", 50).await).await
        });
    }
    assert!(guests.join_all().await.iter().all(|answer| answer.as_deref() == Ok("9933")));
    assert_eq!(times.load(Relaxed), 1);
}

#[tokio::test]
#[ignore = "needs a Redis"]
async fn whoever_comes_back_too_late_writes_nothing() {
    let (house, times) = (here(), AtomicU32::new(0));
    let old = house.exactly("late", MINUTE, async || shelf(&times, "148", 100).await);
    let change = async {
        sleep(Duration::from_millis(50)).await;
        assert!(house.wipe("late").await); // now there are 149
    };
    assert_eq!(tokio::join!(old, change).0.as_deref(), Ok("148"));
    let new = house.exactly("late", MINUTE, async || shelf(&times, "149", 0).await).await;
    assert_eq!((new.as_deref(), times.load(Relaxed)), (Ok("149"), 2));
    let again = house.exactly("late", MINUTE, async || shelf(&times, "?", 0).await).await;
    assert_eq!((again.as_deref(), times.load(Relaxed)), (Ok("149"), 2));
}

#[tokio::test]
#[ignore = "needs a Redis"]
async fn a_no_is_not_kept() {
    let house = here();
    let no = house.exactly("no", MINUTE, async || Err::<String, _>("the shelf is down")).await;
    assert_eq!(no, Err("the shelf is down"));
    let yes = house.exactly("no", MINUTE, async || Ok::<_, &str>("148".to_owned())).await;
    assert_eq!(yes.as_deref(), Ok("148"));
}

#[tokio::test]
#[ignore = "needs a Redis"]
async fn old_but_at_once() {
    let (house, times) = (here(), Arc::new(AtomicU32::new(0)));
    let look = |answer: &'static str| {
        let (house, times) = (house.clone(), Arc::clone(&times));
        async move {
            let age = (Duration::from_millis(100), MINUTE);
            let begin = Instant::now();
            let ask = || async move { shelf(&times, answer, 60).await };
            let page = house.roughly("town", age, ask).await.map(|(text, _)| text);
            (page, begin.elapsed() < Duration::from_millis(40))
        }
    };
    let told = |text: &str, at_once| (Ok(text.to_owned()), at_once);
    assert_eq!(look("one").await, told("one", false)); // nothing is there yet, so we wait
    assert_eq!(look("two").await, told("one", true)); // still fresh
    sleep(Duration::from_millis(120)).await;
    assert_eq!(look("three").await, told("one", true)); // too old, but at once
    assert_eq!(look("four").await, told("one", true)); // somebody is on his way already
    sleep(Duration::from_millis(80)).await;
    assert_eq!(look("five").await, told("three", true));
    assert_eq!(times.load(Relaxed), 2);
}

#[tokio::test]
async fn nobody_is_at_home() {
    let house = Board::at("redis+unix:///there/is/nothing").expect("an address");
    let times = AtomicU32::new(0);
    let begin = Instant::now();
    for _ in 0..100 {
        let answer = house.exactly("hotel", MINUTE, async || shelf(&times, "148", 0).await).await;
        assert_eq!(answer.as_deref(), Ok("148"));
    }
    assert!(!house.wipe("hotel").await);
    assert_eq!(times.load(Relaxed), 100);
    assert!(begin.elapsed() < Duration::from_millis(250), "only the first one may wait");
}

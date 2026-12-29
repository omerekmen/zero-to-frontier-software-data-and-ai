//! Everybody is woken up, nobody is woken up in vain, and whoever moves away leaves no trace.

use std::future::pending;
use std::pin::Pin;
use std::sync::mpsc::channel;
use std::thread;
use std::time::{Duration, Instant};
use street::by_hand::{Bring, bring};
use street::{Sleeper, at_the_door, beside, everybody, nap, run};

fn ms(ms: u64) -> Duration {
    Duration::from_millis(ms)
}

#[test]
fn a_nap_is_never_too_short() {
    let begin = Instant::now();
    run(nap(ms(30)));
    assert!(begin.elapsed() >= ms(30));
}

#[test]
fn two_naps_beside_each_other_are_one_nap() {
    let begin = Instant::now();
    let one = async {
        nap(ms(60)).await;
        "bank"
    };
    let other = async {
        nap(ms(30)).await;
        "courier"
    };
    assert_eq!(run(beside(one, other)), ("bank", "courier"));
    assert!(begin.elapsed() < ms(85));
}

#[test]
fn by_hand_is_the_same_as_from_the_compiler() {
    let begin = Instant::now();
    assert_eq!(run(bring(720)), "Ben comes, and the bank holds 720 cents");
    assert_eq!(run(Bring::Fresh { cents: 720 }), run(bring(720)));
    assert!(begin.elapsed() >= 3 * ms(340));
}

#[test]
#[should_panic(expected = "nobody asks after the answer")]
fn nobody_asks_after_the_answer() {
    let mut wish = Bring::Fresh { cents: 720 };
    run(Pin::new(&mut wish));
    run(Pin::new(&mut wish));
}

#[test]
fn at_the_window_everybody_is_looked_at_twice() {
    let sleepers = |many: u32| -> Vec<Sleeper> {
        (0..many).map(|n| -> Sleeper { Box::pin(nap(ms(20) + n * ms(1))) }).collect()
    };
    assert_eq!(everybody(sleepers(50)), 100);
    assert!(at_the_door(sleepers(50)) > 200);
}

/// Without a knock, there is no morning.
#[test]
fn if_nobody_knocks_he_sleeps_for_ever() {
    let (tell, hear) = channel();
    thread::spawn(move || {
        run(pending::<()>());
        let _ = tell.send(());
    });
    assert!(hear.recv_timeout(ms(200)).is_err());
}

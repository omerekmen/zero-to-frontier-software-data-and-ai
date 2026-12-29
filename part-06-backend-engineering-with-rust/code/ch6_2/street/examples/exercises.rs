//! The programs behind some of the answers.
//!
//!     cargo run --release --example exercises

use std::future::poll_fn;
use std::mem::size_of_val;
use std::pin::pin;
use std::task::Poll;
use std::time::{Duration, Instant};
use street::by_hand::{Bring, bank, couriers};
use street::{Sleeper, beside, everybody, nap, run};

fn ms(ms: u64) -> Duration {
    Duration::from_millis(ms)
}

/// Exercise 2: three people, a bank that needs 200, couriers that need 50, and 3 for the disk.
async fn tap(comes_after: Duration) {
    nap(comes_after).await;
    beside(nap(ms(200)), nap(ms(50))).await;
    nap(ms(3)).await;
}

/// Exercise 4: he says that he is asleep, and rings his own alarm at once.
fn restless(time: Duration) -> impl Future<Output = u64> {
    let (until, mut looks) = (Instant::now() + time, 0);
    poll_fn(move |context| {
        looks += 1;
        if Instant::now() >= until {
            return Poll::Ready(looks);
        }
        context.waker().wake_by_ref();
        Poll::Pending
    })
}

/// Counts how often somebody is looked at.
async fn counted<T>(work: impl Future<Output = T>) -> u64 {
    let (mut work, mut looks) = (pin!(work), 0);
    poll_fn(|context| {
        looks += 1;
        work.as_mut().poll(context).map(|_| looks)
    })
    .await
}

fn main() {
    let sleeper = |after| -> Sleeper { Box::pin(tap(ms(after))) };
    println!("2. {} looks", everybody(vec![sleeper(0), sleeper(10), sleeper(20)]));

    println!(
        "3. counts the lines, and naps       {:5} bytes",
        size_of_val(&arms::counts_and_naps())
    );
    println!("   drop(letter) before the nap      {:5}", size_of_val(&arms::drops_and_naps()));
    println!("   the letter in a block            {:5}", size_of_val(&arms::in_a_block()));
    println!("   the letter in another function   {:5}", size_of_val(&arms::in_a_function()));

    println!(
        "4. {} looks in 250 ms, and a nap needs {}",
        run(restless(ms(250))),
        run(counted(nap(ms(250))))
    );

    let begin = Instant::now();
    run(Bring::Fresh { cents: 720 });
    let row = begin.elapsed().as_millis();
    let begin = Instant::now();
    run(beside(bank(720), couriers()));
    println!(
        "5. one after the other {row} ms, beside each other {} ms",
        begin.elapsed().as_millis()
    );
}

/// Exercise 3: how much does he hold? Nobody needs the letter after the nap.
mod arms {
    use std::hint::black_box;
    use std::time::Duration;
    use street::nap;

    const A_WHILE: Duration = Duration::from_millis(250);

    fn letter() -> [u8; 8_192] {
        black_box([b'\n'; 8_192])
    }

    fn lines(letter: &[u8]) -> usize {
        letter.iter().filter(|&&sign| sign == b'\n').count()
    }

    pub async fn counts_and_naps() -> usize {
        let letter = letter();
        let many = lines(&letter);
        nap(A_WHILE).await;
        many
    }

    #[expect(dropping_copy_types)] // the compiler warns, and this is the exercise
    pub async fn drops_and_naps() -> usize {
        let letter = letter();
        let many = lines(&letter);
        drop(letter);
        nap(A_WHILE).await;
        many
    }

    pub async fn in_a_block() -> usize {
        let many = {
            let letter = letter();
            lines(&letter)
        };
        nap(A_WHILE).await;
        many
    }

    pub async fn in_a_function() -> usize {
        fn many() -> usize {
            lines(&letter())
        }
        let many = many();
        nap(A_WHILE).await;
        many
    }
}

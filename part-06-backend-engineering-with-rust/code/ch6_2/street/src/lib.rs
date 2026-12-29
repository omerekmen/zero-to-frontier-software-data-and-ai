//! A street with sleepers, and one who knocks.
//!
//! This is all that an `async fn` needs in order to run: somebody who looks after the sleepers
//! ([`run`], or [`everybody`] for many of them), and somebody who wakes them up (the thread
//! behind [`nap`]). There is no package, and no `unsafe`.

pub mod by_hand;

use std::collections::BTreeMap;
use std::future::poll_fn;
use std::pin::{Pin, pin};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::mpsc::{Sender, channel};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, Once};
use std::task::{Context, Poll, Wake, Waker};
use std::thread::{self, Thread};
use std::time::{Duration, Instant};

/// The slate on the wall: who wants to be woken up, and when? The earliest one stands on top.
static SLATE: Mutex<BTreeMap<(Instant, u64), Waker>> = Mutex::new(BTreeMap::new());

/// Somebody has written something on the slate.
static NEWS: Condvar = Condvar::new();

fn wall() -> MutexGuard<'static, BTreeMap<(Instant, u64), Waker>> {
    SLATE.lock().expect("nobody falls over while he writes")
}

/// So many people want to be woken up.
pub fn on_the_slate() -> usize {
    wall().len()
}

/// The only one who is awake. In truth, he sleeps, too, but never longer than up to the next
/// time on the slate.
fn knocker_up() {
    let mut slate = wall();
    loop {
        let now = Instant::now();
        slate = match slate.first_key_value() {
            None => NEWS.wait(slate).expect("nobody falls over"),
            Some((&(when, _), _)) if when > now => {
                NEWS.wait_timeout(slate, when - now).expect("nobody falls over").0
            }
            Some(_) => {
                let sleeper = slate.pop_first();
                drop(slate); // while he knocks, others can write on the slate
                if let Some((_, waker)) = sleeper {
                    waker.wake();
                }
                wall()
            }
        };
    }
}

/// Sleeps for a while, and holds nobody up.
pub fn nap(time: Duration) -> Nap {
    static FIRST: Once = Once::new();
    static NUMBER: AtomicU64 = AtomicU64::new(0);
    FIRST.call_once(|| {
        thread::spawn(knocker_up);
    });
    let number = NUMBER.fetch_add(1, Ordering::Relaxed);
    Nap { until: Instant::now() + time, number }
}

/// A sleeper. He knows until when he wants to sleep, and nothing else.
#[derive(Debug)]
pub struct Nap {
    until: Instant,
    number: u64,
}

impl Future for Nap {
    type Output = ();

    fn poll(self: Pin<&mut Self>, context: &mut Context<'_>) -> Poll<()> {
        if Instant::now() >= self.until {
            return Poll::Ready(());
        }
        wall().insert((self.until, self.number), context.waker().clone());
        NEWS.notify_one();
        Poll::Pending
    }
}

/// Whoever moves away wipes his line off the slate.
impl Drop for Nap {
    fn drop(&mut self) {
        wall().remove(&(self.until, self.number));
    }
}

/// To wake up a thread, it is enough to know which one it is.
struct Bed(Thread);

impl Wake for Bed {
    fn wake(self: Arc<Self>) {
        self.0.unpark();
    }
}

/// Runs one future to its end, in this thread. Between two knocks, the thread sleeps.
pub fn run<F: Future>(future: F) -> F::Output {
    let mut future = pin!(future);
    let waker = Waker::from(Arc::new(Bed(thread::current())));
    let mut context = Context::from_waker(&waker);
    loop {
        if let Poll::Ready(result) = future.as_mut().poll(&mut context) {
            return result;
        }
        thread::park(); // until somebody knocks
    }
}

/// Something that somebody else will finish, in a box.
pub type Sleeper<'a> = Pin<Box<dyn Future<Output = ()> + 'a>>;

/// Every house has a window of its own. Whoever knocks there says which house it is.
struct Window {
    house: usize,
    knock: Sender<usize>,
}

impl Wake for Window {
    fn wake(self: Arc<Self>) {
        let _ = self.knock.send(self.house); // if nobody is there any more, this is fine
    }
}

/// Runs many sleepers in this thread, and says how often somebody was looked at.
/// Whoever is not woken up is left in peace.
pub fn everybody(sleepers: Vec<Sleeper<'_>>) -> u64 {
    let (knock, knocks) = channel();
    let mut street: Vec<_> = sleepers
        .into_iter()
        .enumerate()
        .map(|(house, sleeper)| {
            let waker = Waker::from(Arc::new(Window { house, knock: knock.clone() }));
            waker.wake_by_ref(); // everybody is looked at once
            (Some(sleeper), waker)
        })
        .collect();
    let (mut asleep, mut looks) = (street.len(), 0);
    while asleep > 0 {
        let house = knocks.recv().expect("we hold a stick ourselves");
        let (sleeper, waker) = &mut street[house];
        let Some(someone) = sleeper else { continue }; // he has already gone to work
        looks += 1;
        if someone.as_mut().poll(&mut Context::from_waker(waker)).is_ready() {
            *sleeper = None;
            asleep -= 1;
        }
    }
    looks
}

/// The same, but there is only one door for the whole street. At every knock, everybody who is
/// still asleep has to look whether it was for him.
pub fn at_the_door(sleepers: Vec<Sleeper<'_>>) -> u64 {
    let (mut street, mut looks) = (sleepers, 0);
    run(poll_fn(|context| {
        street.retain_mut(|sleeper| {
            looks += 1;
            sleeper.as_mut().poll(context).is_pending()
        });
        if street.is_empty() { Poll::Ready(()) } else { Poll::Pending }
    }));
    looks
}

/// Two at the same time, in one thread. Whoever is ready first waits for the other one.
pub async fn beside<A, B>(one: impl Future<Output = A>, other: impl Future<Output = B>) -> (A, B) {
    let (mut one, mut other) = (pin!(one), pin!(other));
    let (mut a, mut b) = (None, None);
    poll_fn(|context| {
        if a.is_none()
            && let Poll::Ready(done) = one.as_mut().poll(context)
        {
            a = Some(done);
        }
        if b.is_none()
            && let Poll::Ready(done) = other.as_mut().poll(context)
        {
            b = Some(done);
        }
        if a.is_some() && b.is_some() { Poll::Ready(()) } else { Poll::Pending }
    })
    .await;
    a.zip(b).expect("both are ready")
}

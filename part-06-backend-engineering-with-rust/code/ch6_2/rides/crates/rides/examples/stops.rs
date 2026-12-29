//! One wish, three ways to write it, and it stops at every place where it can stop. Is
//! everything right afterwards? The clock stands still, and jumps whenever everybody sleeps.
//!
//!     cargo run --example stops

use city::{Bank, Courier, Couriers, Hold};
use std::cell::Cell;
use std::pin::Pin;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::task::{Context, Poll};
use std::time::Duration;
use tokio::time::{Instant, sleep};
use words::{Cents, Thing};

const UMBRELLA: Thing = Thing(3);
const PRICE: Cents = Cents(720);

/// Everybody whom we need, and a piece of paper in place of the disk.
#[derive(Clone)]
struct World {
    bank: Bank,
    couriers: Couriers,
    stored: Arc<AtomicBool>,
}

impl World {
    fn new() -> Self {
        let ms = Duration::from_millis;
        Self {
            bank: Bank::new(ms(250)),
            couriers: Couriers::new(ms(90), 1),
            stored: Arc::default(),
        }
    }

    /// As soon as a line lies on the truck, the driver stores it, whether we wait or not.
    fn put(&self) {
        self.stored.store(true, Ordering::Relaxed);
    }

    async fn receipt(&self) {
        sleep(Duration::from_millis(3)).await;
    }

    /// Either all of it has happened, or nothing.
    fn verdict(&self) -> String {
        let (money, courier) = (self.bank.holds(UMBRELLA), self.couriers.comes(UMBRELLA));
        match (money, courier, self.stored.load(Ordering::Relaxed)) {
            (true, true, true) => "right, and he comes".into(),
            (false, false, false) => "right, and nothing has happened".into(),
            (money, courier, stored) => {
                let mut wrong = vec![];
                if money && !stored {
                    wrong.push("money held")
                }
                if courier && !stored {
                    wrong.push("courier booked")
                }
                if stored && !(money && courier) {
                    wrong.push("promised, and nobody comes")
                }
                format!("WRONG: {}", wrong.join(", "))
            }
        }
    }
}

/// 1. Everything lies in her hands.
async fn in_her_hands(world: World) {
    let asked = (world.bank.hold(UMBRELLA, PRICE), world.couriers.ask(UMBRELLA));
    let (hold, courier) = tokio::join!(asked.0, asked.1);
    if courier.is_none() {
        return world.bank.give_back(hold).await;
    }
    world.put();
    world.receipt().await;
}

/// What a neighbour has promised us.
enum Promise {
    Money(Hold),
    Somebody(Courier),
}

/// Whoever drops this sends the promise back. A destructor cannot wait, so he asks somebody else
/// to do it.
struct Guard {
    world: World,
    promise: Option<Promise>,
}

impl Guard {
    fn of(world: &World, promise: Promise) -> Self {
        Self { world: world.clone(), promise: Some(promise) }
    }

    /// We need it. Nobody may send it back any more.
    fn keep(mut self) {
        self.promise = None;
    }
}

impl Drop for Guard {
    fn drop(&mut self) {
        let (world, promise) = (self.world.clone(), self.promise.take());
        tokio::spawn(async move {
            match promise {
                Some(Promise::Money(hold)) => world.bank.give_back(hold).await,
                Some(Promise::Somebody(courier)) => world.couriers.send_home(courier).await,
                None => {}
            }
        });
    }
}

/// 2. A guard looks after every promise that has arrived.
async fn with_a_guard(world: World) {
    let money = async {
        let hold = world.bank.hold(UMBRELLA, PRICE).await;
        Guard::of(&world, Promise::Money(hold))
    };
    let courier = async {
        let courier = world.couriers.ask(UMBRELLA).await;
        courier.map(|courier| Guard::of(&world, Promise::Somebody(courier)))
    };
    let (money, courier) = tokio::join!(money, courier);
    let Some(courier) = courier else { return }; // and the guard gives the money back
    world.put(); // from here on, there is no way back
    money.keep();
    courier.keep();
    world.receipt().await;
}

/// 3. The work is a task of its own, and she only waits for it.
async fn a_task_of_its_own(world: World) {
    let _ = tokio::spawn(in_her_hands(world)).await;
}

/// Lets somebody take so many looks, and then drops him, in the middle of whatever he does.
struct StopAfter<'a> {
    work: Pin<Box<dyn Future<Output = ()>>>,
    looks: &'a Cell<u32>,
    limit: u32,
}

impl Future for StopAfter<'_> {
    type Output = bool;

    fn poll(mut self: Pin<&mut Self>, context: &mut Context<'_>) -> Poll<bool> {
        if self.looks.get() == self.limit {
            return Poll::Ready(false);
        }
        self.looks.set(self.looks.get() + 1);
        if self.work.as_mut().poll(context).is_ready() {
            return Poll::Ready(true);
        }
        if self.looks.get() == self.limit { Poll::Ready(false) } else { Poll::Pending }
    }
}

async fn stops(name: &str, wish: impl Fn(World) -> Pin<Box<dyn Future<Output = ()>>>) {
    println!("{name}");
    for limit in 0.. {
        let (world, looks, begin) = (World::new(), Cell::new(0), Instant::now());
        let done = StopAfter { work: wish(world.clone()), looks: &looks, limit }.await;
        let at = begin.elapsed().as_millis();
        sleep(Duration::from_secs(60)).await; // the world goes on
        let when = if done { "done " } else { "stops" };
        println!("  {when} after look {limit} ({at:3} ms)   {}", world.verdict());
        if done {
            break;
        }
    }
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    stops("in her hands", |world| Box::pin(in_her_hands(world))).await;
    stops("with a guard", |world| Box::pin(with_a_guard(world))).await;
    stops("a task of its own", |world| Box::pin(a_task_of_its_own(world))).await;
}

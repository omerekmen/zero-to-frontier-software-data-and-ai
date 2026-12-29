//! Everybody who lives in another house: the bank, and the couriers.
//!
//! They are stand-ins. They only take time, and they keep books, so that we can look later
//! whether everything is right. As soon as a letter to them is in the post, nobody can take it
//! back, even if we do not wait for the answer any more. This is how real neighbours are, too.

use std::collections::BTreeMap;
use std::mem::take;
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::Duration;
use tokio::sync::oneshot;
use tokio::time::sleep;
use words::{Cents, Thing};

/// Half of the time, the letter is on its way, and the other half, the answer. The work in
/// between is a task of its own, because over there, nobody sees whether we still wait.
async fn post<T: Send + 'static>(
    takes: Duration,
    late: Duration,
    work: impl FnOnce() -> T + Send + 'static,
) -> T {
    let (answer, window) = oneshot::channel();
    tokio::spawn(async move {
        sleep(takes / 2 + late).await;
        let done = work();
        sleep(takes / 2).await;
        let _ = answer.send(done); // perhaps nobody waits any more
    });
    window.await.expect("our neighbours always answer")
}

/// The bank holds this money for a wish. Somebody has to take it, or give it back.
#[derive(Debug)]
#[must_use]
pub struct Hold(Thing);

/// The bank. Every wish has a number, and we choose it ourselves: it is the number of the thing.
#[derive(Debug, Clone)]
pub struct Bank {
    takes: Duration,
    late: Arc<Mutex<Duration>>,
    books: Arc<Mutex<BTreeMap<Thing, Cents>>>,
}

impl Bank {
    /// A bank that needs so much time for every answer.
    #[must_use]
    pub fn new(takes: Duration) -> Self {
        Self { takes, late: Arc::default(), books: Arc::default() }
    }

    /// Please hold this money. If the same wish comes twice, it is still held only once.
    pub async fn hold(&self, wish: Thing, money: Cents) -> Hold {
        let books = self.clone();
        post(self.takes, self.late(), move || books.books().insert(wish, money)).await;
        Hold(wish)
    }

    /// Please give it back.
    pub async fn give_back(&self, Hold(wish): Hold) {
        self.forget(wish).await;
    }

    /// Whatever has become of this wish: we do not need the money any more. For this, we need
    /// only our own number, and not the answer of the bank.
    pub async fn forget(&self, wish: Thing) {
        let books = self.clone();
        post(self.takes, self.late(), move || books.books().remove(&wish)).await;
    }

    /// What stands in the books of the bank? Only for us, to look whether everything is right.
    #[must_use]
    pub fn holds(&self, wish: Thing) -> bool {
        self.books().contains_key(&wish)
    }

    /// The next letter to the bank lies around somewhere for a while, and others overtake it.
    pub fn next_letter_is_late(&self, by: Duration) {
        *self.late.lock().expect("nobody falls over in the post") = by;
    }

    fn late(&self) -> Duration {
        take(&mut *self.late.lock().expect("nobody falls over in the post"))
    }

    fn books(&self) -> MutexGuard<'_, BTreeMap<Thing, Cents>> {
        self.books.lock().expect("nobody falls over in the bank")
    }
}

/// Somebody comes. If he is not needed, somebody has to tell him.
#[derive(Debug)]
#[must_use]
pub struct Courier(Thing);

#[derive(Debug, Default)]
struct Rota {
    free: usize,
    booked: Vec<Thing>,
}

/// The couriers.
#[derive(Debug, Clone)]
pub struct Couriers {
    takes: Duration,
    rota: Arc<Mutex<Rota>>,
}

impl Couriers {
    /// So many couriers are free tonight.
    #[must_use]
    pub fn new(takes: Duration, free: usize) -> Self {
        let rota = Rota { free, booked: vec![] };
        Self { takes, rota: Arc::new(Mutex::new(rota)) }
    }

    /// Who comes for this wish? Perhaps nobody.
    pub async fn ask(&self, wish: Thing) -> Option<Courier> {
        let rota = self.clone();
        let somebody = move || {
            let mut rota = rota.rota();
            rota.free = rota.free.checked_sub(1)?;
            rota.booked.push(wish);
            Some(Courier(wish))
        };
        post(self.takes, Duration::ZERO, somebody).await
    }

    /// He is not needed after all.
    pub async fn send_home(&self, Courier(wish): Courier) {
        let rota = self.clone();
        let home = move || {
            let mut rota = rota.rota();
            if let Some(place) = rota.booked.iter().position(|&booked| booked == wish) {
                rota.booked.swap_remove(place);
                rota.free += 1;
            }
        };
        post(self.takes, Duration::ZERO, home).await;
    }

    /// Is somebody on his way? Only for us, to look whether everything is right.
    #[must_use]
    pub fn comes(&self, wish: Thing) -> bool {
        self.rota().booked.contains(&wish)
    }

    fn rota(&self) -> MutexGuard<'_, Rota> {
        self.rota.lock().expect("nobody falls over at the couriers")
    }
}

#[cfg(test)]
mod tests {
    use super::{Bank, Couriers};
    use std::time::Duration;
    use tokio::time::{Instant, sleep, timeout};
    use words::{Cents, Thing};

    const UMBRELLA: Thing = Thing(3);

    #[tokio::test(start_paused = true)]
    async fn the_bank_needs_a_quarter_of_a_second() {
        let (bank, begin) = (Bank::new(Duration::from_millis(250)), Instant::now());
        let hold = bank.hold(UMBRELLA, Cents(720)).await;
        assert_eq!(begin.elapsed(), Duration::from_millis(250));
        assert!(bank.holds(UMBRELLA));
        bank.give_back(hold).await;
        assert!(!bank.holds(UMBRELLA));
    }

    #[tokio::test(start_paused = true)]
    async fn a_letter_in_the_post_cannot_be_taken_back() {
        let bank = Bank::new(Duration::from_millis(250));
        let soon = Duration::from_millis(1);
        assert!(timeout(soon, bank.hold(UMBRELLA, Cents(720))).await.is_err());
        assert!(!bank.holds(UMBRELLA));
        sleep(Duration::from_secs(1)).await;
        assert!(bank.holds(UMBRELLA)); // nobody waits, and the money is held
    }

    #[tokio::test(start_paused = true)]
    async fn there_is_only_one_courier() {
        let couriers = Couriers::new(Duration::from_millis(90), 1);
        let (first, second) = tokio::join!(couriers.ask(Thing(3)), couriers.ask(Thing(4)));
        assert_eq!([first.is_some(), second.is_some()], [true, false]);
        couriers.send_home(first.unwrap()).await;
        assert!(couriers.ask(Thing(4)).await.is_some());
    }
}

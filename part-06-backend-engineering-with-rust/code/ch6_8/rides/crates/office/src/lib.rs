//! The office: who may have what, and what happens if she goes away in the middle?
//!
//! It comes from chapter 6.6, and only its ears are new. Our shelf writes notes now, and the bell
//! wipes them. So whoever listens to the bell has two things to do, and their order matters: first
//! the notes, and then everybody who is waiting. See [`listen`].

use accounts::Account;
use city::{Bank, Couriers};
use shelf::{Asked, Date, Delivery, Fault, Lying, Shelf, Wanted};
use sqlx::Executor;
use sqlx::postgres::PgListener;
use std::sync::Arc;
use std::time::Duration;
use things::{KEEP, bring_home};
use tokio::sync::{OwnedSemaphorePermit, Semaphore, broadcast, oneshot};
use tokio::time::sleep;
use words::{Cents, Ride, Thing};

/// So many wishes, we work on at the same time.
const HANDS: u32 = 20_000;
/// So many times it can ring before somebody who sleeps has missed something.
const RINGS: usize = 1_024;
/// If the database does not answer, we try it again after this time.
const AGAIN: Duration = Duration::from_millis(200);

/// Something that belongs to whoever is asking.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Mine {
    /// Its number.
    pub thing: Thing,
    /// What is it?
    pub what: String,
    /// When did we find it?
    pub day: Date,
    /// What does it cost to bring it home?
    pub cents: Cents,
}

/// As much as somebody can carry at once.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Handful {
    /// The things.
    pub mine: Vec<Mine>,
    /// So far, we have looked. Whoever goes on from here misses nothing.
    pub seen: Thing,
    /// Is there more behind it?
    pub more: bool,
}

/// Why somebody does not get what he wants.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum No {
    /// There is nothing here, or it is not yours. We do not say which.
    Nothing,
    /// The shelf does not answer. Perhaps it has happened, and perhaps it has not. Ask again.
    Down,
    /// All hands are full.
    Full,
}

/// The shelf does not answer.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Down;

/// Somebody who listens to a bell. It says for which number it rings. `None` means that we have not
/// been listening for a moment. Then everybody has to look for himself.
#[derive(Debug)]
pub struct Bell(broadcast::Receiver<Option<u32>>);

impl Bell {
    /// Whatever has rung so far, he has heard. Whoever wants to miss nothing says this first, and
    /// looks afterwards.
    pub fn heard(&mut self) {
        self.0 = self.0.resubscribe();
    }

    /// Waits until it rings for this number, or until nobody knows any more what has happened.
    pub async fn rings_for(&mut self, number: u32) {
        while matches!(self.0.recv().await, Ok(Some(other)) if other != number) {}
    }
}

impl From<Fault> for Down {
    fn from(_: Fault) -> Self {
        Self
    }
}

impl From<Down> for No {
    fn from(_: Down) -> Self {
        Self::Down
    }
}

/// Everything that is needed to give an answer.
#[derive(Debug)]
pub struct Office {
    shelf: Shelf,
    names: Vec<String>, // of all couriers
    found: broadcast::Sender<Option<u32>>,
    brought: broadcast::Sender<Option<u32>>,
    bank: Bank,
    couriers: Couriers,
    hands: Arc<Semaphore>,
    today: Date,
}

impl Office {
    /// Opens the office in the morning. Other houses with the same shelf may be open already.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn open(
        shelf: Shelf,
        today: Date,
        bank: Bank,
        couriers: Couriers,
    ) -> Result<Arc<Self>, Fault> {
        let bells = shelf.bells().await?;
        let (found, brought) = (broadcast::Sender::new(RINGS), broadcast::Sender::new(RINGS));
        let (names, hands) = (shelf.couriers().await?, Arc::new(Semaphore::new(HANDS as usize)));
        shelf.wake_up(); // from now on, it may remember something
        tokio::spawn(listen(shelf.clone(), bells, found.clone(), brought.clone()));
        Ok(Arc::new(Self { shelf, names, found, brought, bank, couriers, hands, today }))
    }

    /// Whose badge is this?
    ///
    /// # Errors
    /// [`Down`]
    pub async fn who(&self, badge: &str) -> Result<Option<Account>, Down> {
        Ok(self.shelf.who(badge).await?)
    }

    /// What this guest has left behind, one after the other, and no more than `most` at once.
    ///
    /// # Errors
    /// [`Down`]
    pub async fn mine(
        &self,
        account: Account,
        after: Thing,
        most: usize,
        wanted: &Wanted,
    ) -> Result<Handful, Down> {
        // We ask for one more. If it is there, we know that there is another page.
        let one_more = i64::try_from(most).unwrap_or(i64::MAX - 1) + 1;
        let (guest, since) = (account.guest, self.since());
        let lying = self.shelf.mine(guest, after, since, wanted, one_more).await?;
        let more = lying.len() > most;
        let mine: Vec<Mine> =
            lying.into_iter().take(most).map(|lying| mine(account, lying)).collect();
        let seen = mine.last().map_or(after, |mine| mine.thing);
        Ok(Handful { mine, seen, more })
    }

    /// One single thing. If it is not hers, there is nothing.
    ///
    /// # Errors
    /// [`Down`]
    pub async fn one(&self, account: Account, thing: Thing) -> Result<Option<Mine>, Down> {
        let lying = self.shelf.one(account.guest, thing, self.since()).await?;
        Ok(lying.map(|lying| mine(account, lying)))
    }

    /// Ana taps *bring it home*. The first tap begins the work, no matter in which house.
    ///
    /// In chapter 6.4, there was no `await` between her tap and the work. Now there is one. If she
    /// hung up exactly there, her wish would stand in the table, and nobody would work on it. So
    /// both of them are in one task, and she only waits for its first word.
    ///
    /// # Errors
    /// See [`No`].
    pub async fn bring(
        self: &Arc<Self>,
        account: Account,
        thing: Thing,
        ring: String,
        floor: Option<i32>,
    ) -> Result<Asked, No> {
        let hand = Arc::clone(&self.hands).try_acquire_owned().map_err(|_| No::Full)?;
        let (tell, asked) = oneshot::channel();
        tokio::spawn(Arc::clone(self).work(account, thing, ring, floor, tell, hand));
        asked.await.unwrap_or(Err(No::Down))
    }

    async fn work(
        self: Arc<Self>,
        account: Account,
        thing: Thing,
        ring: String,
        floor: Option<i32>,
        tell: oneshot::Sender<Result<Asked, No>>,
        _hand: OwnedSemaphorePermit,
    ) {
        let (cents, days) = (bring_home(account.metres), (self.today, self.since()));
        let asked = self.shelf.bring(account.guest, thing, (&ring, floor), cents, days).await;
        let first = matches!(&asked, Ok(Some(asked)) if asked.first);
        let _ = tell.send(asked.map_err(|_| No::Down).and_then(|asked| asked.ok_or(No::Nothing)));
        if !first {
            return; // somebody is already working on it, here or in another house
        }
        // Here, we hold no line. The bank may think as long as it likes.
        let (hold, courier) = tokio::join!(self.bank.hold(thing, cents), self.couriers.ask(thing));
        let turn = thing.0 as usize % self.names.len().max(1);
        if let (Some(_), Some(name)) = (courier, self.names.get(turn)) {
            // Money and courier are booked, so this has to get into the table. We may say it twice,
            // because the second time changes nothing.
            while self.shelf.on_its_way(thing, name).await.is_err() {
                sleep(AGAIN).await;
            }
        } else {
            self.bank.give_back(hold).await;
            while self.shelf.forget(thing).await.is_err() {
                sleep(AGAIN).await;
            }
        }
    }

    /// What has become of a wish?
    ///
    /// # Errors
    /// [`Down`]
    pub async fn delivery(&self, account: Account, thing: Thing) -> Result<Option<Delivery>, Down> {
        Ok(self.shelf.delivery(account.guest, thing).await?)
    }

    /// Ben has found something in his car. It gets the next number.
    ///
    /// # Errors
    /// [`No::Nothing`] if nobody has booked this ride, [`No::Down`] if the shelf does not answer.
    pub async fn find(&self, ride: Ride, what: &str) -> Result<Thing, No> {
        let what = what.trim();
        if what.is_empty() {
            return Err(No::Nothing);
        }
        let found = self.shelf.find(ride, what, self.today).await.map_err(Down::from)?;
        found.ok_or(No::Nothing)
    }

    /// Whenever somebody has found something, in any house, this rings for the number of the guest.
    #[must_use]
    pub fn found(&self) -> Bell {
        Bell(self.found.subscribe())
    }

    /// Whenever something has become of a wish, in any house, this rings for the number of the thing.
    #[must_use]
    pub fn brought(&self) -> Bell {
        Bell(self.brought.subscribe())
    }

    /// Waits until nobody works on a wish any more. If we hold all hands, all hands are free.
    pub async fn quiet(&self) {
        let _ = self.hands.acquire_many(HANDS).await;
    }

    /// What was found on this day or before has gone.
    fn since(&self) -> Date {
        let kept = u16::try_from(KEEP).unwrap_or(u16::MAX);
        let julian = self.today.to_julian_day() - i32::from(kept);
        Date::from_julian_day(julian).unwrap_or(Date::MIN)
    }
}

/// A row becomes something of ours again. What we have promised once stays as it was.
fn mine(account: Account, lying: Lying) -> Mine {
    let Lying { thing, what, day, promised } = lying;
    let cents =
        promised.map_or_else(|| bring_home(account.metres), |cents| Cents(cents.cast_unsigned()));
    Mine { thing: Thing(thing.cast_unsigned()), what, day, cents }
}

/// One line listens for the whole house. If it is cut, nobody can say what we miss. So we forget all
/// notes, and write no new ones, until somebody listens again.
async fn listen(
    shelf: Shelf,
    mut bells: PgListener,
    found: broadcast::Sender<Option<u32>>,
    brought: broadcast::Sender<Option<u32>>,
) {
    loop {
        if let Ok(Some(ring)) = bells.try_recv().await {
            let number = ring.payload().parse().ok();
            match ring.channel() {
                // First the note, and then whoever waits for it. The other way round, he would wake
                // up, read the old note, and go to sleep again.
                "found" => {
                    shelf.has_changed(number);
                    let _ = found.send(number); // perhaps nobody is listening
                }
                "brought" => drop(brought.send(number)),
                _ => shelf.has_changed(number),
            }
            continue;
        }
        shelf.sleep();
        while bells.execute("SELECT 1").await.is_err() {
            sleep(AGAIN).await;
        }
        shelf.wake_up();
        // Whoever waits for news has to look now. Whoever waits for his courier looks after half a
        // second anyway.
        let _ = found.send(None);
    }
}

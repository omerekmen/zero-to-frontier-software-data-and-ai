//! The office: who may have what, and what happens if she goes away in the middle?
//!
//! It comes from chapter 6.2. Two things are new. Somebody can bring something that he has found
//! in his car, while the house is open. And whoever waits for news hears of it.

use accounts::{Account, Accounts};
use archive::{Archive, Broken, Receipt};
use city::{Bank, Couriers};
use std::collections::BTreeMap;
use std::ops::Bound::{Excluded, Included};
use std::path::Path;
use std::sync::{Arc, Mutex, MutexGuard};
use std::{fs, io};
use things::{Found, bring_home};
use tokio::sync::{OwnedSemaphorePermit, Semaphore, watch};
use trips::Trips;
use words::{Cents, Day, Guest, Ride, Thing};

/// So many wishes, we work on at the same time.
const HANDS: u32 = 20_000;

/// What has become of a wish? As long as there is nothing here, somebody is working on it.
type News = Option<Result<OnItsWay, No>>;

/// Something on the shelf. Perhaps somebody is already working on it.
#[derive(Debug)]
struct Lying {
    found: Found,
    wish: Option<watch::Receiver<News>>,
}

/// Everything that was found.
#[derive(Debug, Default)]
struct Shelf {
    things: BTreeMap<Thing, Lying>,
    whole: u32, // up to this number, nothing is missing any more
    last: u32,  // the last number that somebody has got
}

/// Something that belongs to whoever is asking.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Mine {
    /// Its number.
    pub thing: Thing,
    /// What is it?
    pub what: String,
    /// When did we find it?
    pub day: Day,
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

/// Everything that is needed to give an answer.
#[derive(Debug)]
pub struct Office {
    accounts: Accounts,
    trips: Trips,
    shelf: Mutex<Shelf>,
    newest: watch::Sender<u32>,
    archive: Archive,
    bank: Bank,
    couriers: Couriers,
    hands: Arc<Semaphore>,
    today: Day,
}

/// Why somebody does not get what he wants.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum No {
    /// There is nothing here, or it is not yours. We do not say which.
    Nothing,
    /// No courier is free.
    Courier,
    /// We could not store it. So it has not happened.
    NotStored,
    /// All hands are full.
    Full,
}

impl From<Broken> for No {
    fn from(_: Broken) -> Self {
        Self::NotStored
    }
}

/// Somebody is bringing it home. Without a receipt from the disk, nobody can say so.
#[derive(Debug, Clone)]
pub struct OnItsWay {
    /// What is it?
    pub what: String,
    /// What does it cost?
    pub cents: Cents,
    /// It is stored.
    pub receipt: Receipt,
}

/// A wish on which somebody works. Everybody who has tapped can wait for the same one.
#[derive(Debug)]
pub struct Wish {
    /// Was this the first tap?
    pub first: bool,
    news: watch::Receiver<News>,
}

impl Wish {
    /// Waits until something has become of it. Whoever goes away here stops nothing.
    ///
    /// # Errors
    /// See [`No`].
    pub async fn result(&mut self) -> Result<OnItsWay, No> {
        let news = self.news.wait_for(Option::is_some).await;
        news.map_or(Err(No::NotStored), |news| news.clone().unwrap_or(Err(No::NotStored)))
    }

    /// Is somebody still working on it?
    #[must_use]
    pub fn is_open(&self) -> bool {
        self.news.borrow().is_none()
    }
}

impl Office {
    /// Opens the office in the morning, with everything that stands in this folder.
    ///
    /// # Errors
    /// If a file is missing, or if there is a line in it that we do not understand.
    pub fn open(folder: &Path, today: Day, bank: Bank, couriers: Couriers) -> io::Result<Self> {
        let (mut accounts, mut trips) = (Accounts::default(), Trips::default());
        for line in fs::read_to_string(folder.join("accounts.txt"))?.lines() {
            let [badge, guest, metres] = words_of(line)?;
            let (guest, metres) = (Guest(number(guest)?), number(metres)?);
            accounts.add(badge, Account { guest, metres });
        }
        for line in fs::read_to_string(folder.join("trips.txt"))?.lines() {
            let [ride, guest] = words_of(line)?;
            trips.add(Ride(number(ride)?), Guest(number(guest)?));
        }
        let (archive, day, receipt) = Archive::open(&folder.join("day.log"))?;
        let mut shelf = Shelf::default();
        for line in day.lines() {
            remember(&mut shelf.things, line, receipt)?;
        }
        shelf.last = shelf.things.last_key_value().map_or(0, |(thing, _)| thing.0);
        shelf.whole = shelf.last;
        let newest = watch::Sender::new(shelf.whole);
        let (shelf, hands) = (Mutex::new(shelf), Arc::new(Semaphore::new(HANDS as usize)));
        Ok(Self { accounts, trips, shelf, newest, archive, bank, couriers, hands, today })
    }

    /// Whose badge is this?
    #[must_use]
    pub fn who(&self, badge: &str) -> Option<Account> {
        self.accounts.who(badge)
    }

    /// What this guest has left behind, one after the other, and no more than `most` at once. It
    /// ends where the shelf is not complete yet.
    pub fn mine(
        &self,
        account: Account,
        after: Thing,
        most: usize,
        wanted: impl Fn(&str) -> bool,
    ) -> Handful {
        let cents = bring_home(account.metres);
        let shelf = self.shelf();
        let whole = Thing(shelf.whole.max(after.0));
        let mut mine: Vec<Mine> = vec![];
        for (&thing, lying) in shelf.things.range((Excluded(after), Included(whole))) {
            if self.is_hers(account, lying) && wanted(&lying.found.what) {
                if mine.len() == most {
                    let seen = mine.last().map_or(after, |mine| mine.thing);
                    return Handful { mine, seen, more: true };
                }
                let Found { what, day, .. } = lying.found.clone();
                mine.push(Mine { thing, what, day, cents });
            }
        }
        Handful { mine, seen: whole, more: false }
    }

    /// One single thing. If it is not hers, there is nothing.
    #[must_use]
    pub fn one(&self, account: Account, thing: Thing) -> Option<Mine> {
        let shelf = self.shelf();
        let lying = shelf.things.get(&thing).filter(|lying| self.is_hers(account, lying))?;
        let Found { what, day, .. } = lying.found.clone();
        Some(Mine { thing, what, day, cents: bring_home(account.metres) })
    }

    /// Ana taps *bring it home*. The first tap begins the work, and all others only wait for it.
    ///
    /// While somebody decides, nobody else can touch the shelf. There is no `await` here, so
    /// nobody can fall asleep with the shelf in his hands.
    ///
    /// # Errors
    /// See [`No`].
    pub fn bring(self: &Arc<Self>, account: Account, thing: Thing) -> Result<Wish, No> {
        let mut shelf = self.shelf();
        let lying = shelf
            .things
            .get_mut(&thing)
            .filter(|lying| self.is_hers(account, lying))
            .ok_or(No::Nothing)?;
        if let Some(news) = &lying.wish {
            return Ok(Wish { first: false, news: news.clone() }); // we have it already
        }
        let hand = Arc::clone(&self.hands).try_acquire_owned().map_err(|_| No::Full)?;
        let (tell, news) = watch::channel(None);
        lying.wish = Some(news.clone());
        let what = lying.found.what.clone();
        tokio::spawn(Arc::clone(self).work(account, thing, what, tell, hand));
        Ok(Wish { first: true, news })
    }

    /// The wish for this thing, if there is one. Whoever only asks begins nothing.
    #[must_use]
    pub fn wish(&self, account: Account, thing: Thing) -> Option<Wish> {
        let shelf = self.shelf();
        let lying = shelf.things.get(&thing).filter(|lying| self.is_hers(account, lying))?;
        lying.wish.as_ref().map(|news| Wish { first: false, news: news.clone() })
    }

    /// The work behind one wish. It is a task of its own, so nobody can stop it by going away.
    async fn work(
        self: Arc<Self>,
        account: Account,
        thing: Thing,
        what: String,
        tell: watch::Sender<News>,
        _hand: OwnedSemaphorePermit,
    ) {
        let cents = bring_home(account.metres);
        let asked = (self.bank.hold(thing, cents), self.couriers.ask(thing));
        let (hold, courier) = tokio::join!(asked.0, asked.1);
        let result = match courier {
            None => Err(No::Courier),
            Some(_) => {
                let (Thing(n), Guest(g), Cents(c)) = (thing, account.guest, cents);
                let ticket = self.archive.put(&format!("bring {n} {g} {c} {what}"));
                let receipt = self.archive.wait(ticket).await.map_err(No::from);
                receipt.map(|receipt| OnItsWay { what, cents, receipt })
            }
        };
        let failed = result.is_err();
        tell.send_replace(Some(result)); // now Ana has her answer, and nobody waits for the rest
        if failed {
            self.bank.give_back(hold).await;
            if let Some(courier) = courier {
                self.couriers.send_home(courier).await;
            }
            // Only now she may try it again. Letters can overtake each other, and otherwise the
            // bank could give back the money of her new wish.
            if let Some(lying) = self.shelf().things.get_mut(&thing) {
                lying.wish = None;
            }
        }
    }

    /// Ben has found something in his car. It gets the next number.
    ///
    /// # Errors
    /// [`No::Nothing`] if nobody has booked this ride, [`No::NotStored`] if the disk says no.
    pub async fn find(self: &Arc<Self>, ride: Ride, what: &str) -> Result<Thing, No> {
        let what = what.trim();
        if self.trips.guest_of(ride).is_none() || what.is_empty() || what.contains('\n') {
            return Err(No::Nothing);
        }
        let hand = Arc::clone(&self.hands).try_acquire_owned().map_err(|_| No::Full)?;
        let found = Found { what: what.to_owned(), ride, day: self.today };
        // A task of its own. If Ben goes away in the middle, a number would be missing for ever,
        // and nobody would hear any news after it.
        let kept = tokio::spawn(Arc::clone(self).keep(found, hand));
        kept.await.unwrap_or(Err(No::NotStored))
    }

    /// First stored, then told. And told in the right order.
    async fn keep(self: Arc<Self>, found: Found, _hand: OwnedSemaphorePermit) -> Result<Thing, No> {
        let (thing, ticket) = {
            let mut shelf = self.shelf();
            shelf.last += 1;
            let (n, Ride(ride), Day(day)) = (shelf.last, found.ride, found.day);
            (Thing(n), self.archive.put(&format!("found {n} {ride} {day} {}", found.what)))
        };
        self.archive.wait(ticket).await?;
        let mut shelf = self.shelf();
        shelf.things.insert(thing, Lying { found, wish: None });
        // Perhaps number 6 is here before number 5. Whoever heard of 6 now would never hear of 5.
        while shelf.things.contains_key(&Thing(shelf.whole + 1)) {
            shelf.whole += 1;
        }
        self.newest.send_replace(shelf.whole);
        Ok(thing)
    }

    /// It rings whenever there is something new. The number says how far one can look now.
    #[must_use]
    pub fn news(&self) -> watch::Receiver<u32> {
        self.newest.subscribe()
    }

    /// Waits until nobody works on a wish any more. If we hold all hands, all hands are free.
    pub async fn quiet(&self) {
        let _ = self.hands.acquire_many(HANDS).await;
    }

    fn is_hers(&self, account: Account, lying: &Lying) -> bool {
        self.trips.guest_of(lying.found.ride) == Some(account.guest)
            && (lying.wish.is_some() || lying.found.on_the_shelf(self.today))
    }

    fn shelf(&self) -> MutexGuard<'_, Shelf> {
        self.shelf.lock().expect("nobody falls over while he holds the shelf")
    }
}

/// Reads one line of the day again.
fn remember(shelf: &mut BTreeMap<Thing, Lying>, line: &str, receipt: Receipt) -> io::Result<()> {
    let (event, rest) = line.split_once(' ').ok_or_else(|| strange(line))?;
    match event {
        "found" => {
            let [thing, ride, day, what] = first_words(rest)?;
            let (ride, day) = (Ride(number(ride)?), Day(number(day)?));
            let found = Found { what: what.to_owned(), ride, day };
            shelf.insert(Thing(number(thing)?), Lying { found, wish: None });
        }
        "bring" => {
            let [thing, _, cents, what] = first_words(rest)?;
            let (what, cents) = (what.to_owned(), Cents(number(cents)?));
            let (_, news) = watch::channel(Some(Ok(OnItsWay { what, cents, receipt })));
            let lying = shelf.get_mut(&Thing(number(thing)?));
            lying.ok_or_else(|| strange(line))?.wish = Some(news);
        }
        _ => return Err(strange(line)),
    }
    Ok(())
}

/// The first words of a line. The last one takes everything that is left.
fn first_words<const N: usize>(line: &str) -> io::Result<[&str; N]> {
    let words: Vec<&str> = line.splitn(N, ' ').collect();
    words.try_into().map_err(|_| strange(line))
}

fn words_of<const N: usize>(line: &str) -> io::Result<[&str; N]> {
    let words: Vec<&str> = line.split(' ').collect();
    words.try_into().map_err(|_| strange(line))
}

fn number(word: &str) -> io::Result<u32> {
    word.parse().map_err(|_| strange(word))
}

fn strange(line: &str) -> io::Error {
    io::Error::other(format!("I do not understand this line: {line}"))
}

#[cfg(test)]
mod tests {
    use super::Office;
    use city::{Bank, Couriers};
    use std::path::{Path, PathBuf};
    use std::sync::Arc;
    use std::time::Duration;
    use std::{env, fs, process};
    use tokio::task::{JoinSet, yield_now};
    use words::{Day, Ride, Thing};

    /// A folder with one guest and one ride. It disappears at the end.
    struct Evening(PathBuf);

    impl Evening {
        fn new(name: &str) -> Self {
            let folder = env::temp_dir().join(format!("office-{name}-{}", process::id()));
            fs::create_dir_all(&folder).expect("there is room for a folder");
            fs::write(folder.join("accounts.txt"), "ana-17 1 2000\n").expect("written");
            fs::write(folder.join("trips.txt"), "7 1\n").expect("written");
            fs::write(folder.join("day.log"), "found 1 7 3 black umbrella\n").expect("written");
            Self(folder)
        }

        fn open(&self) -> Arc<Office> {
            open(&self.0)
        }
    }

    impl Drop for Evening {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    fn open(folder: &Path) -> Arc<Office> {
        let bank = Bank::new(Duration::from_millis(2));
        let couriers = Couriers::new(Duration::from_millis(1), usize::MAX);
        Arc::new(Office::open(folder, Day(12), bank, couriers).expect("the folder is fine"))
    }

    #[tokio::test]
    async fn a_find_is_stored_and_gets_the_next_number() {
        let evening = Evening::new("find");
        let office = evening.open();
        assert_eq!(office.find(Ride(7), " grey hat ").await, Ok(Thing(2)));
        assert!(office.find(Ride(8), "grey hat").await.is_err()); // nobody has booked this ride
        assert!(office.find(Ride(7), "grey\nhat").await.is_err()); // this would be two lines
        drop(office);
        let ana = open(&evening.0);
        let ana = ana.one(ana.who("ana-17").expect("we know her"), Thing(2));
        assert_eq!(ana.map(|mine| mine.what), Some("grey hat".to_owned()));
    }

    /// A hundred drivers find something at the same time, and somebody listens. Whenever the bell
    /// rings, he looks behind his bookmark. In the end, he has everything once, and in order.
    #[tokio::test(flavor = "multi_thread", worker_threads = 4)]
    async fn nobody_who_listens_misses_a_thing() {
        let evening = Evening::new("news");
        let office = evening.open();
        let ana = office.who("ana-17").expect("we know her");
        let (listener, mut news) = (Arc::clone(&office), office.news());
        let listener = tokio::spawn(async move {
            let (mut heard, mut seen) = (vec![], Thing(0));
            while heard.len() < 101 {
                news.borrow_and_update();
                let handful = listener.mine(ana, seen, 7, |_| true);
                seen = handful.seen;
                heard.extend(handful.mine.into_iter().map(|mine| mine.thing.0));
                if !handful.more && heard.len() < 101 {
                    news.changed().await.expect("the office is open");
                }
            }
            heard
        });
        let mut drivers = JoinSet::new();
        for n in 0..100 {
            let office = Arc::clone(&office);
            drivers.spawn(async move {
                for _ in 0..n % 5 {
                    yield_now().await;
                }
                office.find(Ride(7), "blue scarf").await.expect("stored")
            });
        }
        drivers.join_all().await;
        let heard = listener.await.expect("he has heard everything");
        assert_eq!(heard, (1..=101).collect::<Vec<_>>());
    }
}

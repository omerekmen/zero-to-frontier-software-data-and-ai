//! The office: who may have what, and what happens if she goes away in the middle?

use accounts::{Account, Accounts};
use archive::{Archive, Broken, Receipt};
use city::{Bank, Couriers};
use std::collections::BTreeMap;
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

/// Everything that is needed to give an answer.
#[derive(Debug)]
pub struct Office {
    accounts: Accounts,
    trips: Trips,
    shelf: Mutex<BTreeMap<Thing, Lying>>,
    archive: Archive,
    bank: Bank,
    couriers: Couriers,
    hands: Arc<Semaphore>,
    today: Day,
}

/// Why somebody does not get what he wants.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum No {
    /// We do not know this badge.
    Stranger,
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
        let mut shelf = BTreeMap::new();
        for line in day.lines() {
            remember(&mut shelf, line, receipt)?;
        }
        let (shelf, hands) = (Mutex::new(shelf), Arc::new(Semaphore::new(HANDS as usize)));
        Ok(Self { accounts, trips, shelf, archive, bank, couriers, hands, today })
    }

    /// Everything of this guest that we have found, and what it costs to bring it home.
    ///
    /// # Errors
    /// [`No::Stranger`]
    pub fn mine(&self, badge: &str) -> Result<Vec<(Thing, String, Cents)>, No> {
        let account = self.accounts.who(badge).ok_or(No::Stranger)?;
        let price = bring_home(account.metres);
        let shelf = self.shelf();
        let mine = shelf
            .iter()
            .filter(|(_, lying)| self.is_hers(account, lying))
            .map(|(&thing, lying)| (thing, lying.found.what.clone(), price))
            .collect();
        Ok(mine)
    }

    /// Ana taps *bring it home*. The first tap begins the work, and all others only wait for it.
    ///
    /// While somebody decides, nobody else can touch the shelf. There is no `await` here, so
    /// nobody can fall asleep with the shelf in his hands.
    ///
    /// # Errors
    /// See [`No`].
    pub fn bring(self: &Arc<Self>, badge: &str, thing: Thing) -> Result<Wish, No> {
        let account = self.accounts.who(badge).ok_or(No::Stranger)?;
        let mut shelf = self.shelf();
        let lying = shelf
            .get_mut(&thing)
            .filter(|lying| self.is_hers(account, lying))
            .ok_or(No::Nothing)?;
        if let Some(news) = &lying.wish {
            return Ok(Wish { first: false, news: news.clone() }); // she has tapped twice
        }
        let hand = Arc::clone(&self.hands).try_acquire_owned().map_err(|_| No::Full)?;
        let (tell, news) = watch::channel(None);
        lying.wish = Some(news.clone());
        let what = lying.found.what.clone();
        tokio::spawn(Arc::clone(self).work(account, thing, what, tell, hand));
        Ok(Wish { first: true, news })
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
            if let Some(lying) = self.shelf().get_mut(&thing) {
                lying.wish = None;
            }
        }
    }

    /// Waits until nobody works on a wish any more. If we hold all hands, all hands are free.
    pub async fn quiet(&self) {
        let _ = self.hands.acquire_many(HANDS).await;
    }

    fn is_hers(&self, account: Account, lying: &Lying) -> bool {
        self.trips.guest_of(lying.found.ride) == Some(account.guest)
            && (lying.wish.is_some() || lying.found.on_the_shelf(self.today))
    }

    fn shelf(&self) -> MutexGuard<'_, BTreeMap<Thing, Lying>> {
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

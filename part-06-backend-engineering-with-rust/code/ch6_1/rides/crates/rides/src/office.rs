//! The office: who may have what, and what happens if she taps twice?

use accounts::{Account, Accounts};
use kept::{Broken, Kept, Receipt, Ticket};
use std::collections::BTreeMap;
use std::path::Path;
use std::sync::{Mutex, MutexGuard};
use std::{fs, io};
use things::{Found, bring_home};
use trips::Trips;
use watch::Watch;
use words::{Cents, Day, Guest, Ride, Thing};

/// Something on the shelf. Perhaps somebody is already on his way with it.
#[derive(Debug)]
struct Lying {
    found: Found,
    on_its_way: Option<Ticket>,
}

/// Everything that is needed to give an answer.
#[derive(Debug)]
pub struct Office {
    accounts: Accounts,
    trips: Trips,
    shelf: Mutex<BTreeMap<Thing, Lying>>,
    kept: Kept,
    today: Day,
}

/// Why somebody does not get what he wants.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum No {
    /// We do not know this badge.
    Stranger,
    /// There is nothing here, or it is not yours. We do not say which.
    Nothing,
    /// We could not store it. So it has not happened.
    NotStored,
}

impl From<Broken> for No {
    fn from(_: Broken) -> Self {
        Self::NotStored
    }
}

/// Somebody is bringing it home. Without a receipt from the disk, nobody can say so.
#[derive(Debug)]
pub struct OnItsWay {
    /// What is it?
    pub what: String,
    /// What does it cost?
    pub cents: Cents,
    /// Was this the first tap?
    pub first: bool,
    /// It is stored.
    pub receipt: Receipt,
}

impl Office {
    /// Opens the office in the morning, with everything that stands in this folder.
    ///
    /// # Errors
    /// If a file is missing, or if there is a line in it that we do not understand.
    pub fn open(folder: &Path, today: Day) -> io::Result<Self> {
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
        let (kept, day) = Kept::open(&folder.join("day.log"))?;
        let mut shelf = BTreeMap::new();
        for line in day.lines() {
            remember(&mut shelf, line)?;
        }
        let shelf = Mutex::new(shelf);
        Ok(Self {
            accounts,
            trips,
            shelf,
            kept,
            today,
        })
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

    /// Ana taps *bring it home*.
    ///
    /// # Errors
    /// See [`No`].
    pub fn bring(&self, badge: &str, thing: Thing, watch: &Watch) -> Result<OnItsWay, No> {
        let account = watch.station("who", || self.accounts.who(badge));
        let account = account.ok_or(No::Stranger)?;
        let decided = watch.station("decide", || self.decide(account, thing))?;
        let (what, cents, ticket, first) = decided;
        let receipt = watch.station("store", || self.kept.wait(ticket))?;
        Ok(OnItsWay {
            what,
            cents,
            first,
            receipt,
        })
    }

    /// While somebody decides, nobody else can touch the shelf. So two taps never meet here.
    fn decide(&self, account: Account, thing: Thing) -> Result<(String, Cents, Ticket, bool), No> {
        let mut shelf = self.shelf();
        let lying = shelf
            .get_mut(&thing)
            .filter(|lying| self.is_hers(account, lying))
            .ok_or(No::Nothing)?;
        let (what, cents) = (lying.found.what.clone(), bring_home(account.metres));
        if let Some(ticket) = lying.on_its_way {
            return Ok((what, cents, ticket, false)); // she has tapped twice
        }
        let (Thing(n), Guest(g), Cents(c)) = (thing, account.guest, cents);
        let ticket = self.kept.put(&format!("bring {n} {g} {c} {what}"));
        lying.on_its_way = Some(ticket);
        Ok((what, cents, ticket, true))
    }

    fn is_hers(&self, account: Account, lying: &Lying) -> bool {
        self.trips.guest_of(lying.found.ride) == Some(account.guest)
            && (lying.on_its_way.is_some() || lying.found.on_the_shelf(self.today))
    }

    fn shelf(&self) -> MutexGuard<'_, BTreeMap<Thing, Lying>> {
        self.shelf
            .lock()
            .expect("nobody falls over while he holds the shelf")
    }
}

/// Reads one line of the day again.
fn remember(shelf: &mut BTreeMap<Thing, Lying>, line: &str) -> io::Result<()> {
    let (event, rest) = line.split_once(' ').ok_or_else(|| strange(line))?;
    match event {
        "found" => {
            let [thing, ride, day, what] = first_words(rest)?;
            let (ride, day) = (Ride(number(ride)?), Day(number(day)?));
            let what = what.to_owned();
            let lying = Lying {
                found: Found { what, ride, day },
                on_its_way: None,
            };
            shelf.insert(Thing(number(thing)?), lying);
        }
        "bring" => {
            let [thing, _] = first_words(rest)?;
            let lying = shelf.get_mut(&Thing(number(thing)?));
            lying.ok_or_else(|| strange(line))?.on_its_way = Some(Ticket::EARLIER);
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

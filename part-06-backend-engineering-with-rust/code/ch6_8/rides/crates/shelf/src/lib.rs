//! The shelf of chapter 6.6, and a few notes in front of it.
//!
//! The office, the counter and both doors use this crate as they have used the old one, and nobody
//! there notices that somebody remembers something. Two things stand on our notes: whose badge is
//! this, and what lies on the shelf for this guest?

pub use old::{Asked, Date, Delivery, Fault, Lying, Wanted};

use accounts::Account;
use notes::Notes;
use sqlx::migrate::{MigrateError, Migrator};
use sqlx::postgres::{PgConnection, PgListener, PgPool};
use sqlx::{Connection, query, query_scalar};
use std::sync::{Arc, LazyLock};
use std::time::Duration;
use tokio::time::sleep;
use words::{Cents, Guest, Ride, Thing};

/// So many guests have a note.
const ROOM: usize = 10_000;
/// The bell says when a note is wrong. This is only for the day on which the bell is broken, and
/// nobody notices it.
const GOOD_FOR: Duration = Duration::from_mins(10);
/// So many times, a change of our tables lets everybody else pass before it gives up.
const TRIES: u32 = 100;

/// All changes of our tables: those of chapter 6.6, and the new ones.
static TABLES: LazyLock<Migrator> = LazyLock::new(|| {
    static NEW: Migrator = sqlx::migrate!();
    Migrator::with_migrations(old::TABLES.iter().chain(NEW.iter()).cloned().collect())
});

/// Everything that lies on the shelf for one guest.
type List = Arc<[Lying]>;

/// The shelf, and our notes.
#[derive(Debug, Clone)]
pub struct Shelf {
    old: old::Shelf,
    notes: Arc<Desk>,
}

/// Our notes. As long as nobody listens to the bell, there are none.
#[derive(Debug)]
struct Desk {
    badges: Notes<String, Account>,
    lists: Notes<u32, List>,
}

impl Desk {
    fn sleep(&self) {
        self.badges.sleep();
        self.lists.sleep();
    }
}

impl Shelf {
    /// Opens the lines to the old shelf. The desk is still empty, and nobody writes notes yet.
    ///
    /// # Errors
    /// If nobody is at home at this address.
    pub async fn open(address: &str, most: u32) -> Result<Self, Fault> {
        let old = old::Shelf::open(address, most).await?;
        let desk = Desk { badges: Notes::new(ROOM, GOOD_FOR), lists: Notes::new(ROOM, GOOD_FOR) };
        desk.sleep();
        Ok(Self { old, notes: Arc::new(desk) })
    }

    /// For everybody who wants to ask something else.
    #[must_use]
    pub fn lines(&self) -> &PgPool {
        self.old.lines()
    }

    /// Changes the tables, as in chapter 6.6. From then on they ring, and somebody listens.
    ///
    /// # Errors
    /// If somebody has changed a file that was used already, or if the database says no.
    pub async fn renew(&self) -> Result<(), MigrateError> {
        match self.old.renew().await {
            Err(MigrateError::VersionMissing(3)) => {} // the bells are there already
            done => done?,
        }
        let mut line = PgConnection::connect_with(&self.lines().connect_options()).await?;
        query("SET lock_timeout = '50ms'").execute(&mut line).await?;
        for _ in 1..TRIES {
            match TABLES.run(&mut line).await {
                Err(no) if is_busy(&no) => sleep(Duration::from_millis(100)).await,
                done => return done,
            }
        }
        TABLES.run(&mut line).await
    }

    /// Whose badge is this? A badge that we do not know gets no note. Otherwise, somebody who only
    /// tries out words could fill our whole desk.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn who(&self, badge: &str) -> Result<Option<Account>, Fault> {
        let notes = &self.notes.badges;
        if let Some(account) = notes.get(badge) {
            return Ok(Some(account));
        }
        let heard = notes.heard();
        let account = self.old.who(badge).await?;
        if let Some(account) = account {
            notes.keep(heard, badge.to_owned(), account);
        }
        Ok(account)
    }

    /// Everything that lies here for this guest, from our note, or from the shelf.
    async fn list(&self, guest: Guest) -> Result<List, Fault> {
        let notes = &self.notes.lists;
        if let Some(list) = notes.get(&guest.0) {
            return Ok(list);
        }
        let heard = notes.heard();
        let (all, begin) = (Wanted::default(), Date::from_ordinal_date(1, 1));
        let begin = begin.unwrap_or(Date::MIN);
        let list: List = self.old.mine(guest, Thing(0), begin, &all, i64::MAX).await?.into();
        notes.keep(heard, guest.0, Arc::clone(&list));
        Ok(list)
    }

    /// What this guest has left behind, one after the other. What is older than `since` has gone,
    /// unless somebody has asked for it. All pages come from the same note, and also whatever
    /// somebody wants to see.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn mine(
        &self,
        guest: Guest,
        after: Thing,
        since: Date,
        wanted: &Wanted,
        most: i64,
    ) -> Result<Vec<Lying>, Fault> {
        let list = self.list(guest).await?;
        let page = list
            .iter()
            .filter(|lying| lying.thing > after.0.cast_signed())
            .filter(|lying| is_here(lying, since) && is_wanted(lying, wanted))
            .take(usize::try_from(most).unwrap_or(0));
        Ok(page.cloned().collect())
    }

    /// One single thing. If it is not hers, there is nothing.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn one(
        &self,
        guest: Guest,
        thing: Thing,
        since: Date,
    ) -> Result<Option<Lying>, Fault> {
        let list = self.list(guest).await?;
        let place = list.binary_search_by_key(&thing.0.cast_signed(), |lying| lying.thing);
        let lying = place.ok().and_then(|place| list.get(place));
        Ok(lying.filter(|lying| is_here(lying, since)).cloned())
    }

    /// Ana taps *bring it home*. Whoever changes something wipes the note before he says that it is
    /// done. Then nobody can ask us and see less than he has written himself.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn bring(
        &self,
        guest: Guest,
        thing: Thing,
        ring: (&str, Option<i32>),
        cents: Cents,
        days: (Date, Date),
    ) -> Result<Option<Asked>, Fault> {
        let asked = self.old.bring(guest, thing, ring, cents, days).await;
        self.notes.lists.wipe(&guest.0);
        asked
    }

    /// Somebody is on his way.
    ///
    /// # Errors
    /// If the database does not answer. Then nobody knows about it, and it has not happened.
    pub async fn on_its_way(&self, thing: Thing, courier: &str) -> Result<(), Fault> {
        self.old.on_its_way(thing, courier).await
    }

    /// No courier is free, so there is no wish any more. She can try it again.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn forget(&self, thing: Thing) -> Result<(), Fault> {
        let done = self.old.forget(thing).await;
        let number = thing.0.cast_signed();
        self.notes.lists.wipe_where(|_, list| list.iter().any(|lying| lying.thing == number));
        done
    }

    /// What has become of a wish? This may change at any moment, so nobody writes it on a note.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn delivery(&self, guest: Guest, thing: Thing) -> Result<Option<Delivery>, Fault> {
        self.old.delivery(guest, thing).await
    }

    /// Somebody has found something. It gets the next number, and the bell rings in every house.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn find(&self, ride: Ride, what: &str, day: Date) -> Result<Option<Thing>, Fault> {
        let thing = self.old.find(ride, what, day).await?;
        if thing.is_some() {
            let whose = "SELECT guest FROM rides WHERE ride = $1";
            let guest: i32 =
                query_scalar(whose).bind(ride.0.cast_signed()).fetch_one(self.lines()).await?;
            self.notes.lists.wipe(&guest.cast_unsigned());
        }
        Ok(thing)
    }

    /// Everybody who can bring something home.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn couriers(&self) -> Result<Vec<String>, Fault> {
        self.old.couriers().await
    }

    /// A line on which we only listen. To the two bells of chapter 6.6 comes a third one: `changed`
    /// rings with the number of a guest whose page is wrong now. Whoever listens has to call
    /// [`Shelf::has_changed`] each time, and [`Shelf::sleep`] if the line is cut.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn bells(&self) -> Result<PgListener, Fault> {
        let mut bells = self.old.bells().await?;
        bells.listen("changed").await?;
        // Out of its box, a listener opens a new line first, and only then says that the old one was
        // cut. We want to know it at once.
        bells.eager_reconnect(false);
        Ok(bells)
    }

    /// Something has changed for this guest. If nobody knows for whom, all notes go.
    pub fn has_changed(&self, guest: Option<u32>) {
        let Desk { badges, lists } = &*self.notes;
        let Some(guest) = guest else { return (lists.wipe_all(), badges.wipe_all()).0 };
        lists.wipe(&guest);
        badges.wipe_where(|_, account| account.guest.0 == guest);
    }

    /// Nobody listens any more. Whoever cannot be told that he is wrong must not remember anything.
    pub fn sleep(&self) {
        self.notes.sleep();
    }

    /// Somebody listens, so we may write notes.
    pub fn wake_up(&self) {
        self.notes.badges.wake_up();
        self.notes.lists.wake_up();
    }

    /// So many notes lie on our desk: badges, and lists.
    #[must_use]
    pub fn remembered(&self) -> (usize, usize) {
        (self.notes.badges.len(), self.notes.lists.len())
    }
}

/// Things that are older have gone, unless somebody has asked for them.
fn is_here(lying: &Lying, since: Date) -> bool {
    lying.day > since || lying.promised.is_some()
}

/// The same question as in the SQL of chapter 6.6: which kind of thing is it?
fn is_wanted(lying: &Lying, wanted: &Wanted) -> bool {
    let last = lying.what.rsplit(' ').next().unwrap_or_default();
    let known = |words: &Vec<String>| words.iter().any(|word| word == last);
    wanted.last_words.as_ref().is_none_or(|words| known(words) != wanted.all_others)
}

/// Somebody uses the table, and we did not want to wait any longer.
fn is_busy(no: &MigrateError) -> bool {
    let (MigrateError::Execute(why) | MigrateError::ExecuteMigration(why, _)) = no else {
        return false;
    };
    why.as_database_error().and_then(|why| why.code()).as_deref() == Some("55P03")
}

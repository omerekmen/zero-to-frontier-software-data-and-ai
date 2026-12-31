//! The porter: who is standing at the door, and how do we know it?
//!
//! There are five ways to come in: with digits that we send to a phone, with a key, with a spare
//! code, with an invitation, and with a letter for programs. All of them end in the same way, with a
//! [`Badge`]. And from then on, there is only one question: whose badge is this? See [`Porter::who`].

mod badge;
mod digits;
mod keys;
mod letter;
mod people;
mod slips;

pub use badge::Badge;
pub use digits::Phone;
pub use keys::Key;
pub use people::{Colleague, Line};
pub use webauthn_rs::prelude as passkeys;

use badge::Seal;
use notes::Notes;
use rights::{Holder, Visitor};
use slips::Slips;
use sqlx::migrate::{MigrateError, Migrator};
use sqlx::postgres::{PgConnection, PgListener, PgPool};
use sqlx::{Connection, Executor, query};
use std::error::Error;
use std::sync::Arc;
use std::time::Duration;
use tokio::time::sleep;
use webauthn_rs::prelude::Url;
use webauthn_rs::{Webauthn, WebauthnBuilder};

/// The database does not answer.
pub type Fault = sqlx::Error;

/// So many people have a note on our desk.
const ROOM: usize = 10_000;
/// And after so long, we look again, even if no bell has rung.
const GOOD_FOR: Duration = Duration::from_mins(10);
/// If nobody listens to the bell, we try it again after this time.
const AGAIN: Duration = Duration::from_millis(200);
/// So many times, a change of our tables lets everybody else pass before it gives up.
const TRIES: u32 = 100;

/// Why somebody does not come in. We do not tell him more than this.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum No {
    /// This does not open the door.
    Stranger,
    /// Something of ours does not answer. Come back a little later.
    Down,
}

impl From<sqlx::Error> for No {
    fn from(_: sqlx::Error) -> Self {
        Self::Down
    }
}

impl From<redis::RedisError> for No {
    fn from(_: redis::RedisError) -> Self {
        Self::Down
    }
}

/// Somebody who brings messages to phones.
pub trait Post: Send + Sync {
    /// Sends these words to this phone.
    fn send(&self, phone: &Phone, words: &str);
}

/// Where does our house stand? A passkey is only good for this one.
#[derive(Debug, Clone)]
pub struct Site {
    /// The name, such as `rides.example`.
    pub name: String,
    /// The whole address, such as `https://rides.example`.
    pub origin: String,
}

impl Site {
    /// `https://rides.example`, without anything behind it.
    #[must_use]
    pub fn read(origin: &str) -> Option<Self> {
        let address = Url::parse(origin).ok()?;
        let name = address.host_str()?.to_owned();
        (address.origin().ascii_serialization() == origin)
            .then(|| Self { name, origin: origin.to_owned() })
    }
}

/// The porter.
pub struct Porter {
    lines: PgPool,
    slips: Slips,
    keys: Webauthn,
    site: Site,
    pepper: Box<[u8]>,
    post: Box<dyn Post>,
    notes: Notes<Seal, Visitor>,
}

impl std::fmt::Debug for Porter {
    /// The pepper must not get into a log.
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Porter").field("site", &self.site).finish_non_exhaustive()
    }
}

impl Porter {
    /// The porter begins his work: he changes the tables if this is necessary, and listens to the bell.
    ///
    /// # Errors
    /// If the database does not answer, or if one of the addresses is none.
    pub async fn at_work(
        lines: PgPool,
        board: &str,
        site: Site,
        pepper: &[u8],
        post: Box<dyn Post>,
    ) -> Result<Arc<Self>, Box<dyn Error>> {
        renew(&lines).await?;
        let address = Url::parse(&site.origin)?;
        let keys = WebauthnBuilder::new(&site.name, &address)?.rp_name("Rides").build()?;
        let slips = Slips::at(board)?;
        let notes = Notes::new(ROOM, GOOD_FOR);
        let bells = bells(&lines).await?;
        let pepper = pepper.into();
        let porter = Arc::new(Self { lines, slips, keys, site, pepper, post, notes });
        tokio::spawn(listen(Arc::clone(&porter), bells));
        Ok(porter)
    }

    /// Where our house stands.
    #[must_use]
    pub const fn site(&self) -> &Site {
        &self.site
    }

    /// For everybody who wants to ask something else.
    #[must_use]
    pub const fn lines(&self) -> &PgPool {
        &self.lines
    }

    fn has_rung(&self, bell: &str) {
        match bell.split_once(' ') {
            Some(("badge", seal)) => {
                let hex = |two: &[u8]| {
                    std::str::from_utf8(two).ok().and_then(|two| u8::from_str_radix(two, 16).ok())
                };
                let seal: Vec<u8> = seal.as_bytes().chunks(2).filter_map(hex).collect();
                match seal.try_into() {
                    Ok(seal) => self.notes.wipe(&seal),
                    Err(_) => self.notes.wipe_all(),
                }
            }
            Some(("person", number)) => {
                let person = number.parse().map(Holder::Person).ok();
                self.notes.wipe_where(|_, who| person.as_ref().is_none_or(|it| *it == who.holder));
            }
            _ => self.notes.wipe_all(),
        }
    }
}

/// Changes the tables, as in the chapters 6.6 and 6.8: with a line of our own, and without making
/// anybody wait.
async fn renew(lines: &PgPool) -> Result<(), MigrateError> {
    let mut ours: Migrator = sqlx::migrate!();
    ours.set_ignore_missing(true); // the first three belong to the shelf
    let mut line = PgConnection::connect_with(&lines.connect_options()).await?;
    query("SET lock_timeout = '50ms'").execute(&mut line).await?;
    for _ in 1..TRIES {
        match ours.run(&mut line).await {
            Err(no) if is_busy(&no) => sleep(Duration::from_millis(100)).await,
            done => return done,
        }
    }
    ours.run(&mut line).await
}

/// Somebody uses the table, and we did not want to wait any longer.
fn is_busy(no: &MigrateError) -> bool {
    let (MigrateError::Execute(why) | MigrateError::ExecuteMigration(why, _)) = no else {
        return false;
    };
    why.as_database_error().and_then(|why| why.code()).as_deref() == Some("55P03")
}

async fn bells(lines: &PgPool) -> Result<PgListener, Fault> {
    let mut bells = PgListener::connect_with(lines).await?;
    bells.listen("door").await?;
    bells.eager_reconnect(false);
    Ok(bells)
}

/// Whoever is dismissed in one house must not walk around in the others. If our line is cut, nobody can
/// tell us about it, so we believe no note, and look up every badge.
async fn listen(porter: Arc<Porter>, mut bells: PgListener) {
    loop {
        if let Ok(Some(ring)) = bells.try_recv().await {
            porter.has_rung(ring.payload());
            continue;
        }
        porter.notes.sleep();
        while bells.execute("SELECT 1").await.is_err() {
            sleep(AGAIN).await;
        }
        porter.notes.wake_up();
    }
}

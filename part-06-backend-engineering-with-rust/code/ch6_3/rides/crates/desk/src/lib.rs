//! What all doors share.
//!
//! A door reads letters and writes answers. Everything else happens here, and nothing here knows
//! what a header is. The office comes from chapter 6.2, and nobody has changed a line of it.

mod polite;

pub use polite::Polite;

use bytes::Bytes;
use city::{Bank, Couriers};
use rides::office::{No, Office, OnItsWay};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::path::Path;
use std::pin::pin;
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::Duration;
use std::{env, io};
use tokio::net::{TcpListener, TcpStream};
use tokio::runtime::Handle;
use tokio::signal::unix::{SignalKind, signal};
use tokio::sync::{Semaphore, watch};
use tokio::time::{sleep, timeout};
use words::{Day, Thing};

/// So long, a letter may take to arrive.
pub const LETTER: Duration = Duration::from_secs(10);
/// So long, the line may be silent between two letters.
pub const SILENCE: Duration = Duration::from_secs(30);
/// So long, everybody who is inside has for his answer when we close.
pub const GOODBYE: Duration = Duration::from_secs(5);
/// So many people may be in the house at the same time.
pub const SEATS: u32 = 15_000;
/// A photo is never larger than this.
pub const LONGEST_PHOTO: usize = 2 * 1024 * 1024;
/// And a note is never longer than this.
pub const LONGEST_NOTE: usize = 4 * 1024;
/// After this time, Ana hears that we are still working on it.
const BUDGET: Duration = Duration::from_millis(500);

/// The answer of `/health`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct Health {
    /// We are here.
    pub ok: bool,
}

/// Something that somebody has lost, and we have found.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Lost {
    /// Its number.
    pub thing: u32,
    /// What is it?
    pub what: String,
    /// What does it cost to bring it home?
    pub home: String,
}

/// Where does the courier ring?
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Note {
    /// The name at the bell.
    pub ring: String,
    /// The floor, if there is more than one.
    pub floor: Option<i8>,
}

/// Something is on its way.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Coming {
    /// What is it?
    #[serde(rename = "on its way")]
    pub what: String,
    /// What does it cost?
    pub home: String,
}

/// We need a moment longer, and she does not have to wait for it.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct Working {
    /// What are we doing?
    #[serde(rename = "we are")]
    pub we_are: &'static str,
}

/// The body of a 202.
pub const STILL_WORKING: Working = Working { we_are: "still working on it" };

/// What has become of the wish?
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Said {
    /// Somebody is bringing it, and it was your first tap.
    Now(Coming),
    /// You have tapped before.
    Before(Coming),
    /// The bank needs its time. The work goes on.
    Working,
}

/// Why somebody does not get what he wants.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Refused {
    /// We do not know this badge.
    Stranger,
    /// There is nothing here, or it is not yours. We do not say which.
    Nothing,
    /// Nothing here can do this.
    Method,
    /// No courier is free.
    Courier,
    /// It could not be stored, so it has not happened.
    NotStored,
    /// Too many people are here.
    Full,
    /// This is no JSON.
    NoJson,
    /// It should be JSON, and it does not even say so.
    Kind,
    /// It is JSON, but not what we need.
    Wrong,
    /// It is too long.
    TooLong,
    /// It takes too long.
    Late,
    /// It can be read in two ways, and we do not guess.
    Doubtful,
}

impl From<No> for Refused {
    fn from(no: No) -> Self {
        match no {
            No::Stranger => Self::Stranger,
            No::Nothing => Self::Nothing,
            No::Courier => Self::Courier,
            No::NotStored => Self::NotStored,
            No::Full => Self::Full,
        }
    }
}

/// The body of every answer that says no.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct Sorry {
    /// Why?
    pub error: &'static str,
}

impl Refused {
    /// The number for the machine.
    #[must_use]
    pub fn status(self) -> u16 {
        match self {
            Self::Doubtful | Self::NoJson => 400,
            Self::Stranger => 401,
            Self::Nothing => 404,
            Self::Method => 405,
            Self::Late => 408,
            Self::Courier => 409,
            Self::TooLong => 413,
            Self::Kind => 415,
            Self::Wrong => 422,
            Self::NotStored => 500,
            Self::Full => 503,
        }
    }

    /// The words for people.
    #[must_use]
    pub fn sorry(self) -> Sorry {
        let error = match self {
            Self::Doubtful => "I cannot read this",
            Self::NoJson => "this is no JSON",
            Self::Stranger => "who are you?",
            Self::Nothing => "nothing here",
            Self::Method => "this is not possible here",
            Self::Courier => "no courier is free",
            Self::TooLong => "this is too long",
            Self::Late => "this takes too long",
            Self::Kind => "please send JSON",
            Self::Wrong => "where shall we ring?",
            Self::NotStored => "please try again later",
            Self::Full => "too many people are here, please come back in a minute",
        };
        Sorry { error }
    }
}

/// Everything that a door needs.
#[derive(Debug)]
pub struct Desk {
    office: Arc<Office>,
    home: Handle,
    photos: Mutex<BTreeMap<Thing, Bytes>>,
    notes: Mutex<BTreeMap<Thing, Note>>,
}

impl Desk {
    /// Opens the office. The bank needs so many milliseconds for every answer. Whoever opens it
    /// must be at home in a runtime that lives until the end of the day.
    ///
    /// # Errors
    /// If a file is missing, or if there is a line in it that we do not understand.
    pub fn open(folder: &Path, today: Day, bank: u64) -> io::Result<Self> {
        let bank = Bank::new(Duration::from_millis(bank));
        let couriers = Couriers::new(Duration::from_millis(90), usize::MAX);
        let office = Arc::new(Office::open(folder, today, bank, couriers)?);
        let home = Handle::current();
        Ok(Self { office, home, photos: Mutex::default(), notes: Mutex::default() })
    }

    /// Everything that this guest has lost, and we have found.
    ///
    /// # Errors
    /// [`Refused::Stranger`]
    pub fn things(&self, badge: &str) -> Result<Vec<Lost>, Refused> {
        let mine = self.office.mine(badge)?;
        let one = |(Thing(thing), what, home): (_, _, words::Cents)| {
            let home = home.to_string();
            Lost { thing, what, home }
        };
        Ok(mine.into_iter().map(one).collect())
    }

    /// Ana taps *bring it home*. She waits for half a second at most, and the work goes on.
    ///
    /// # Errors
    /// See [`Refused`].
    pub async fn bring(&self, badge: &str, thing: u32, note: Note) -> Result<Said, Refused> {
        if note.ring.trim().is_empty() || note.ring.chars().count() > 40 {
            return Err(Refused::Wrong);
        }
        let mut wish = {
            // A door may have a runtime of its own, which ends when the door closes. The work that
            // begins here belongs to the house.
            let _at_home = self.home.enter();
            self.office.bring(badge, Thing(thing))?
        };
        locked(&self.notes).insert(Thing(thing), note);
        let Ok(result) = timeout(BUDGET, wish.result()).await else {
            return Ok(Said::Working);
        };
        let OnItsWay { what, cents, .. } = result?;
        let coming = Coming { what, home: cents.to_string() };
        Ok(if wish.first { Said::Now(coming) } else { Said::Before(coming) })
    }

    /// A photo of the thing, so that the courier takes the right umbrella.
    ///
    /// # Errors
    /// See [`Refused`].
    pub fn keep_photo(&self, badge: &str, thing: u32, photo: Bytes) -> Result<(), Refused> {
        self.is_hers(badge, thing)?;
        locked(&self.photos).insert(Thing(thing), photo);
        Ok(())
    }

    /// The photo again.
    ///
    /// # Errors
    /// See [`Refused`].
    pub fn photo(&self, badge: &str, thing: u32) -> Result<Bytes, Refused> {
        self.is_hers(badge, thing)?;
        locked(&self.photos).get(&Thing(thing)).cloned().ok_or(Refused::Nothing)
    }

    /// Is it hers? A door can ask this before it reads two million signs.
    ///
    /// # Errors
    /// [`Refused::Stranger`] or [`Refused::Nothing`]
    pub fn is_hers(&self, badge: &str, thing: u32) -> Result<(), Refused> {
        let mine = self.office.mine(badge)?;
        mine.iter().any(|(Thing(other), ..)| *other == thing).then_some(()).ok_or(Refused::Nothing)
    }

    /// Waits until nobody works on a wish any more.
    pub async fn quiet(&self) {
        self.office.quiet().await;
    }
}

fn locked<T>(shelf: &Mutex<T>) -> MutexGuard<'_, T> {
    shelf.lock().expect("nobody falls over while he holds the shelf")
}

/// Reads a note. All doors use the same two mistakes: this is no JSON, and this is not what we need.
///
/// # Errors
/// [`Refused::NoJson`] or [`Refused::Wrong`]
pub fn note(body: &[u8]) -> Result<Note, Refused> {
    serde_json::from_slice(body)
        .map_err(|why| if why.is_data() { Refused::Wrong } else { Refused::NoJson })
}

/// `Bearer ana-17`: only the last word is the badge.
#[must_use]
pub fn badge(field: Option<&str>) -> &str {
    field.and_then(|field| field.strip_prefix("Bearer ")).unwrap_or_default().trim()
}

/// Does this field say that it is JSON?
#[must_use]
pub fn is_json(field: Option<&str>) -> bool {
    let kind = field.unwrap_or_default().split(';').next().unwrap_or_default();
    kind.trim().eq_ignore_ascii_case("application/json")
}

/// `server FOLDER PORT DAY [BANK]`: opens the desk, and a door on this computer. Only our own
/// computer can call.
///
/// # Errors
/// If a word is missing, or if the office or the door cannot be opened.
pub fn open() -> io::Result<(Arc<Desk>, TcpListener)> {
    let args: Vec<String> = env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let (folder, port, day, bank) = match args.as_slice() {
        ["server", folder, port, day] => (folder, port, day, "250"),
        ["server", folder, port, day, bank] => (folder, port, day, *bank),
        _ => return Err(io::Error::other("server FOLDER PORT DAY [BANK]")),
    };
    let number = |word: &str| word.parse::<u32>().map_err(io::Error::other);
    let port = u16::try_from(number(port)?).map_err(io::Error::other)?;
    let desk = Desk::open(Path::new(folder), Day(number(day)?), u64::from(number(bank)?))?;
    let door = rides::server::open(port)?;
    println!("open at {}", door.local_addr()?);
    Ok((Arc::new(desk), door))
}

/// The loop from chapter 6.2, for every door that has none of its own. Whoever calls gets a seat
/// and a task. When somebody has told us to stop, `closing` becomes true. Then nobody comes in any
/// more, whoever is inside gets his answer, and every wish that has begun is finished.
pub async fn welcome<P>(
    desk: &Desk,
    door: TcpListener,
    one_phone: impl Fn(TcpStream, watch::Receiver<bool>) -> P,
) where
    P: Future<Output = ()> + Send + 'static,
{
    let seats = Arc::new(Semaphore::new(SEATS as usize));
    let (close, closing) = watch::channel(false);
    let mut stop = pin!(told_to_stop());
    loop {
        let next = async {
            let seat = Arc::clone(&seats).acquire_owned().await;
            (seat, door.accept().await)
        };
        let (seat, phone) = tokio::select! {
            () = &mut stop => break,
            next = next => next,
        };
        match (seat, phone) {
            (Ok(seat), Ok((phone, _))) => {
                manners(&phone);
                let phone = one_phone(phone, closing.clone());
                tokio::spawn(async move {
                    phone.await;
                    drop(seat);
                });
            }
            _ => sleep(Duration::from_millis(100)).await, // too many open lines. Not for ever
        }
    }
    drop(door);
    close.send_replace(true);
    let quiet = async {
        let _ = seats.acquire_many(SEATS).await;
        desk.quiet().await;
    };
    let _ = timeout(GOODBYE, quiet).await;
    println!("everybody has gone home");
}

/// What the system has to know about every line. An answer does not wait until there are more of
/// them. And if somebody asks for a photo and then does not listen, his line ends.
pub fn manners(phone: &TcpStream) {
    let _ = phone.set_nodelay(true);
    #[cfg(target_os = "linux")]
    let _ = socket2::SockRef::from(phone).set_tcp_user_timeout(Some(LETTER));
}

/// Waits until somebody tells us to stop: the system, or Ctrl-C.
pub async fn told_to_stop() {
    let (terminate, interrupt) = (signal(SignalKind::terminate()), signal(SignalKind::interrupt()));
    let (Ok(mut terminate), Ok(mut interrupt)) = (terminate, interrupt) else { return };
    tokio::select! {
        _ = terminate.recv() => {},
        _ = interrupt.recv() => {},
    }
}

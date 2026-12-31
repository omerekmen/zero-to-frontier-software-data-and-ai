//! A board in the corridor, and every house can see it. It is Redis, and we talk to it through the
//! crate `redis`.
//!
//! Whatever stands here is a copy. If the board is gone, we ask the shelf, and nobody may notice
//! anything, except that it takes a little longer.

use redis::aio::{ConnectionManager, ConnectionManagerConfig};
use redis::{Client, Cmd, FromRedisValue, RedisResult, cmd};
use std::hash::{BuildHasher, RandomState};
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::time::{Duration, SystemTime, UNIX_EPOCH};
use tokio::time::{Instant, sleep, timeout};

/// If the board does not answer in this time, we go without it. It may never be slower than the
/// shelf.
const PATIENCE: Duration = Duration::from_millis(50);
/// And then nobody asks it again for so long.
const PAUSE: Duration = Duration::from_secs(1);
/// Whoever puts a slip on the board has so much time to come back. Then somebody else may go.
const SLIP: Duration = Duration::from_secs(3);
/// Whoever finds a slip of somebody else looks again after this time.
const AGAIN: Duration = Duration::from_millis(10);

/// The board.
#[derive(Clone)]
pub struct Board {
    line: ConnectionManager,
    house: Arc<str>,
    slips: Arc<AtomicU64>,
    pause: Arc<AtomicU64>, // until this moment, nobody asks
    patience: Duration,
}

/// What stands there?
enum Found {
    /// A note.
    Note(String),
    /// Somebody else has gone to ask.
    Slip,
    /// Nothing. So our own slip lies there now.
    Nothing,
}

impl Board {
    /// The board at this address, such as `redis://127.0.0.1/`. The first question opens the line,
    /// and if it is cut, a new one is opened in the background.
    ///
    /// # Errors
    /// If this is no address.
    pub fn at(address: &str) -> RedisResult<Self> {
        let line = Client::open(address)?.get_connection_manager_lazy(
            ConnectionManagerConfig::new().set_max_delay(Duration::from_secs(1)),
        )?;
        // Every house needs a name of its own, so that nobody mixes up the slips.
        let house = format!("{:x}", RandomState::new().hash_one("house")).into();
        let (slips, pause) = (Arc::default(), Arc::default());
        Ok(Self { line, house, slips, pause, patience: PATIENCE })
    }

    /// The same board, but we wait for so long until we believe that it is gone.
    #[must_use]
    pub fn patient(self, patience: Duration) -> Self {
        Self { patience, ..self }
    }

    /// The way in which most houses do it. If there is no note, everybody who comes goes and asks, and
    /// writes one. In this chapter, we see twice why this is not enough.
    ///
    /// # Errors
    /// Those of `ask`.
    pub async fn simply<E, F: Future<Output = Result<String, E>>>(
        &self,
        key: &str,
        good_for: Duration,
        ask: impl FnOnce() -> F,
    ) -> Result<String, E> {
        if let Some(Some(note)) = self.tell(cmd("GET").arg(key)).await {
            return Ok(note);
        }
        let answer = ask().await?;
        let long = about(good_for);
        self.tell::<()>(cmd("SET").arg(key).arg(&answer).arg("PX").arg(long)).await;
        Ok(answer)
    }

    /// The answer has to be right. So one single key is enough for both: a note, which begins with
    /// `=`, or the slip of whoever is asking at the moment, which begins with `?`. Whoever changes
    /// something wipes it.
    ///
    /// # Errors
    /// Those of `ask`.
    pub async fn exactly<E, F: Future<Output = Result<String, E>>>(
        &self,
        key: &str,
        good_for: Duration,
        ask: impl FnOnce() -> F,
    ) -> Result<String, E> {
        let (slip, begin) = (self.slip(), Instant::now());
        loop {
            match self.look(key, &slip).await {
                Some(Found::Note(answer)) => return Ok(answer),
                Some(Found::Nothing) => break,
                Some(Found::Slip) if begin.elapsed() < SLIP => sleep(AGAIN).await,
                _ => return ask().await, // he does not come back, or there is no board
            }
        }
        let answer = ask().await;
        // Only if our slip is still there. If not, something has changed in the meantime, and our
        // answer may be older than that.
        let told = match &answer {
            Ok(text) => cmd("SET")
                .arg(key)
                .arg(format!("={text}"))
                .arg("IFEQ")
                .arg(&slip)
                .arg("PX")
                .arg(about(good_for))
                .take(),
            Err(_) => cmd("DELEX").arg(key).arg("IFEQ").arg(&slip).take(),
        };
        self.tell::<()>(&told).await;
        answer
    }

    /// Something has changed, and it is stored already. The note is wrong now, and a slip does not
    /// count any more. If this says no, the note stays until it gets too old.
    pub async fn wipe(&self, key: &str) -> bool {
        self.tell::<()>(cmd("DEL").arg(key)).await.is_some()
    }

    /// The answer may be a little old. As long as it is `fresh`, nobody asks. After that, it is
    /// still `usable` for a while: everybody gets it at once, and one of us goes for a new one.
    /// With the answer comes how long it stays fresh. Whoever hands it on has to say this, too.
    ///
    /// # Errors
    /// Those of `ask`.
    pub async fn roughly<E, F>(
        &self,
        key: &str,
        (fresh, usable): (Duration, Duration),
        ask: impl FnOnce() -> F,
    ) -> Result<(String, Duration), E>
    where
        F: Future<Output = Result<String, E>> + Send + 'static,
        E: Send + 'static,
    {
        let there: Option<String> = self.tell(cmd("GET").arg(key)).await.flatten();
        let renew = || self.clone().renew(key.to_owned(), (fresh, usable), ask());
        let Some((until, text)) = there.as_deref().and_then(|note| note.split_once(' ')) else {
            return renew().await;
        };
        let rest = until.parse::<u64>().unwrap_or(0).saturating_sub(now());
        if rest == 0 && self.is_mine(key).await {
            tokio::spawn(renew()); // nobody waits for it
        }
        Ok((text.to_owned(), Duration::from_millis(rest)))
    }

    async fn renew<E, F: Future<Output = Result<String, E>>>(
        self,
        key: String,
        (fresh, usable): (Duration, Duration),
        ask: F,
    ) -> Result<(String, Duration), E> {
        let (text, rest) = (ask.await?, about(fresh));
        let note = format!("{} {text}", now() + rest);
        let long = u64::try_from(usable.as_millis()).unwrap_or(u64::MAX);
        self.tell::<()>(cmd("SET").arg(key).arg(note).arg("PX").arg(long)).await;
        Ok((text, Duration::from_millis(rest)))
    }

    /// Looks, and puts our slip there if there is nothing. For Redis, this is one single step.
    async fn look(&self, key: &str, slip: &str) -> Option<Found> {
        let mut told = cmd("SET");
        told.arg(key).arg(slip).arg("NX").arg("GET").arg("PX").arg(SLIP.as_millis() as u64);
        let there: Option<String> = self.tell(&told).await?;
        Some(match there.as_deref().map(|text| text.strip_prefix('=')) {
            Some(Some(note)) => Found::Note(note.to_owned()),
            Some(None) => Found::Slip,
            None => Found::Nothing,
        })
    }

    /// Am I the one who goes? The slip gets lost by itself. So even if the shelf does not answer,
    /// nobody asks more often than that.
    async fn is_mine(&self, key: &str) -> bool {
        let mut told = cmd("SET");
        told.arg(format!("{key}?")).arg(&*self.house).arg("NX");
        told.arg("PX").arg(SLIP.as_millis() as u64);
        matches!(self.tell::<Option<String>>(&told).await, Some(Some(_)))
    }

    /// Tells the board something. `None` means that it is not there, or too slow.
    async fn tell<T: FromRedisValue>(&self, told: &Cmd) -> Option<T> {
        if now() < self.pause.load(Relaxed) {
            return None;
        }
        let mut line = self.line.clone();
        let answer =
            timeout(self.patience, told.query_async(&mut line)).await.ok().and_then(Result::ok);
        if answer.is_none() {
            self.pause.store(now() + PAUSE.as_millis() as u64, Relaxed);
        }
        answer
    }

    fn slip(&self) -> String {
        format!("?{}-{}", self.house, self.slips.fetch_add(1, Relaxed))
    }
}

/// Nearly so long, but not for all notes the same. Otherwise, all of them get too old in the same
/// moment.
fn about(time: Duration) -> u64 {
    let dice = RandomState::new().hash_one("dice") % 201; // from 0 to 200
    u64::try_from(time.as_millis()).unwrap_or(u64::MAX / 2_000) * (900 + dice) / 1_000
}

/// The clock on the wall, in milliseconds.
fn now() -> u64 {
    let since = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default();
    u64::try_from(since.as_millis()).unwrap_or(u64::MAX)
}

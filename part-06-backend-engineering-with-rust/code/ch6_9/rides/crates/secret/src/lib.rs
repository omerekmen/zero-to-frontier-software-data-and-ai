//! Passwords, as a house should keep them.
//!
//! We never keep a password. We stir it with a little salt, and with a pepper that stands in another
//! place, and we keep what comes out. This needs time and a lot of room, and both are on purpose:
//! a thief who has stolen our table needs the same time and the same room for every single guess.

mod known;

pub use known::{Bad, look_at};

use argon2::password_hash::phc::PasswordHash;
use argon2::{Algorithm, Argon2, Params, PasswordHasher, PasswordVerifier, Version};
use sha2::{Digest, Sha256};
use std::fmt::Write;
use std::sync::Arc;
use tokio::sync::{Semaphore, TryAcquireError};
use tokio::task::spawn_blocking;

/// So much room, in KiB. It is what OWASP asks for at the moment, and it can grow.
const ROOM: u32 = 19 * 1024;
/// So many times, we go through the whole room.
const TIMES: u32 = 2;
/// Two people at the same time use one stove each. Only a thief would send more of them.
const STOVES: usize = 2;
/// So many people may wait for a stove.
const QUEUE: usize = 32;
/// In front of what comes from the old list.
const OLD: &str = "old:";

/// Does this password fit?
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Fits {
    /// No.
    No,
    /// Yes.
    Yes,
    /// Yes, and please keep this from now on. What you have now was not stirred well enough.
    YesAndKeep(String),
}

/// Too many people want something from us at the same moment.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Full;

/// Here we stir.
#[derive(Clone)]
pub struct Kitchen {
    pepper: Arc<[u8]>,
    stoves: Arc<Semaphore>,
    queue: Arc<Semaphore>,
    nobody: Arc<str>, // what we look at if we do not know this name
}

impl Kitchen {
    /// The pepper is the same for all passwords, and it does not stand in the database.
    ///
    /// # Panics
    /// If the pepper is longer than 4 GiB.
    #[must_use]
    pub fn new(pepper: &[u8]) -> Self {
        let pepper: Arc<[u8]> = pepper.into();
        let nobody = stir(&pepper, "nobody has this password").into();
        let (stoves, queue) = (Semaphore::new(STOVES), Semaphore::new(STOVES + QUEUE));
        Self { pepper, stoves: Arc::new(stoves), queue: Arc::new(queue), nobody }
    }

    /// Somebody has chosen a new password. This is what we may keep.
    ///
    /// # Errors
    /// [`Full`]
    pub async fn new_password(&self, password: &str) -> Result<String, Full> {
        let (pepper, password) = (Arc::clone(&self.pepper), password.to_owned());
        self.cook(move || stir(&pepper, &password)).await
    }

    /// Is this the right one? `None` means that we do not know this name at all. Then we stir as
    /// well, and say no: otherwise, the quick answer would tell a thief which names we know.
    ///
    /// # Errors
    /// [`Full`]
    pub async fn fits(&self, password: &str, kept: Option<&str>) -> Result<Fits, Full> {
        let known = kept.is_some();
        let kept = kept.unwrap_or(&self.nobody).to_owned();
        let (pepper, password) = (Arc::clone(&self.pepper), password.to_owned());
        let fits = self.cook(move || look(&pepper, &password, &kept)).await?;
        Ok(if known { fits } else { Fits::No })
    }

    /// Every pot needs 19 MiB. So there are only a few stoves, and whoever comes while the queue is
    /// full has to go. Without this, a thousand wrong passwords would need 19 GiB.
    async fn cook<T: Send + 'static>(
        &self,
        work: impl FnOnce() -> T + Send + 'static,
    ) -> Result<T, Full> {
        let _place = match self.queue.try_acquire() {
            Ok(place) => place,
            Err(TryAcquireError::NoPermits | TryAcquireError::Closed) => return Err(Full),
        };
        let stove = Arc::clone(&self.stoves).acquire_owned().await.map_err(|_| Full)?;
        let done = spawn_blocking(move || {
            let _stove = stove; // even if somebody hangs up, the stove is hot until the end
            work()
        });
        done.await.map_err(|_| Full)
    }
}

impl std::fmt::Debug for Kitchen {
    /// The pepper must not get into a log.
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Kitchen").finish_non_exhaustive()
    }
}

/// The old list of our colleagues: only SHA-256, and no salt. We do not know their passwords. But we
/// can stir what we have, at once and for all of them, and burn the old list.
///
/// # Panics
/// Never, as long as our numbers are ones that Argon2 allows.
#[must_use]
pub fn rescue(pepper: &[u8], old: &str) -> String {
    format!("{OLD}{}", stir(pepper, old))
}

/// What stood in the old list.
#[must_use]
pub fn as_in_the_old_list(password: &str) -> String {
    Sha256::digest(password).iter().fold(String::new(), |mut text, byte| {
        let _ = write!(text, "{byte:02x}");
        text
    })
}

fn cook(pepper: &[u8]) -> Argon2<'_> {
    let much = Params::new(ROOM, TIMES, 1, None).expect("numbers that Argon2 allows");
    Argon2::new_with_secret(pepper, Algorithm::Argon2id, Version::V0x13, much)
        .expect("a pepper of less than 4 GiB")
}

fn stir(pepper: &[u8], password: &str) -> String {
    let stirred = cook(pepper).hash_password(password.as_bytes());
    stirred.expect("the operating system gives us random numbers").to_string()
}

fn look(pepper: &[u8], password: &str, kept: &str) -> Fits {
    let (old, said) = match kept.strip_prefix(OLD) {
        Some(kept) => (Some(kept), as_in_the_old_list(password)),
        None => (None, password.to_owned()),
    };
    let Ok(stirred) = PasswordHash::new(old.unwrap_or(kept)) else { return Fits::No };
    let cook = cook(pepper);
    if cook.verify_password(said.as_bytes(), &stirred).is_err() {
        return Fits::No;
    }
    // Only now, and never again until he comes back, we know the password. So this is the moment.
    let today = Params::try_from(&stirred).is_ok_and(|much| {
        (much.m_cost(), much.t_cost()) == (ROOM, TIMES) // as much as today?
    });
    if old.is_none() && today { Fits::Yes } else { Fits::YesAndKeep(stir(pepper, password)) }
}

//! Answers that somebody may need again. They live in the memory of one house, and nothing here
//! needs a package of others, except the clock and the tasks of Tokio.

mod room;
mod together;

pub use room::Room;
pub use together::Together;

use std::borrow::Borrow;
use std::hash::Hash;
use std::sync::{Mutex, MutexGuard, PoisonError};
use std::time::Duration;
use tokio::time::Instant;

/// An answer, and until when it is good.
#[derive(Debug)]
struct Until<V> {
    answer: V,
    until: Instant,
}

/// So many times, somebody has told us that something has changed.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Heard(u64);

#[derive(Debug)]
struct Desk<K, V> {
    room: Room<K, Until<V>>,
    heard: u64,
    awake: bool,
}

/// A few notes on the desk of one house. Every note gets too old after a while, even if nobody
/// says anything.
#[derive(Debug)]
pub struct Notes<K, V> {
    desk: Mutex<Desk<K, V>>,
    good_for: Duration,
}

impl<K: Clone + Eq + Hash, V: Clone> Notes<K, V> {
    /// Room for so many notes, and each one is good for so long.
    #[must_use]
    pub fn new(most: usize, good_for: Duration) -> Self {
        let desk = Desk { room: Room::new(most), heard: 0, awake: true };
        Self { desk: Mutex::new(desk), good_for }
    }

    /// Nobody can break a note in the middle, so it does not matter if somebody has panicked.
    fn desk(&self) -> MutexGuard<'_, Desk<K, V>> {
        self.desk.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// What stands on the note, if there is one, and if it is still good.
    pub fn get<Q: Eq + Hash + ?Sized>(&self, key: &Q) -> Option<V>
    where
        K: Borrow<Q>,
    {
        let mut desk = self.desk();
        let note = desk.room.get(key)?;
        if Instant::now() < note.until {
            return Some(note.answer.clone());
        }
        desk.room.wipe(key);
        None
    }

    /// Whoever wants to write a note asks for this first, and goes to the shelf afterwards.
    pub fn heard(&self) -> Heard {
        Heard(self.desk().heard)
    }

    /// Keeps an answer, but only if nobody has told us about a change since then. The answer could
    /// be older than this change, and we cannot know it.
    pub fn keep(&self, since: Heard, key: K, answer: V) -> bool {
        let mut desk = self.desk();
        let quiet = desk.awake && desk.heard == since.0;
        if quiet {
            desk.room.keep(key, Until { answer, until: Instant::now() + self.good_for });
        }
        quiet
    }

    /// Something has changed, and this note is wrong now.
    pub fn wipe(&self, key: &K) {
        let mut desk = self.desk();
        desk.heard += 1;
        desk.room.wipe(key);
    }

    /// Something has changed, and we have to look which notes are wrong now.
    pub fn wipe_where(&self, mut which: impl FnMut(&K, &V) -> bool) {
        let mut desk = self.desk();
        desk.heard += 1;
        desk.room.wipe_where(|key, note| which(key, &note.answer));
    }

    /// Nobody can say what has changed.
    pub fn wipe_all(&self) {
        self.wipe_where(|_, _| true);
    }

    /// Nobody can tell us about changes any more. So we forget everything, and keep nothing.
    pub fn sleep(&self) {
        self.wipe_all();
        self.desk().awake = false;
    }

    /// Somebody listens again.
    pub fn wake_up(&self) {
        self.desk().awake = true;
    }

    /// So many notes lie here.
    pub fn len(&self) -> usize {
        self.desk().room.len()
    }

    /// Is the desk empty?
    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }
}

#[cfg(test)]
mod tests {
    use super::Notes;
    use std::time::Duration;
    use tokio::time::advance;

    #[tokio::test(start_paused = true)]
    async fn a_note_gets_too_old() {
        let notes = Notes::new(10, Duration::from_secs(60));
        assert!(notes.keep(notes.heard(), "hotel", 148));
        advance(Duration::from_secs(59)).await;
        assert_eq!(notes.get(&"hotel"), Some(148));
        advance(Duration::from_secs(1)).await;
        assert_eq!(notes.get(&"hotel"), None);
        assert!(notes.is_empty());
    }

    #[tokio::test]
    async fn whoever_comes_back_too_late_writes_nothing() {
        let notes = Notes::new(10, Duration::from_secs(60));
        let before = notes.heard();
        notes.wipe(&"hotel"); // the bell rings while he is on his way
        assert!(!notes.keep(before, "hotel", 148));
        assert_eq!(notes.get(&"hotel"), None);
        assert!(notes.keep(notes.heard(), "hotel", 149));
        assert_eq!(notes.get(&"hotel"), Some(149));
    }

    #[tokio::test]
    async fn some_of_them_or_all() {
        let notes = Notes::new(10, Duration::from_secs(60));
        for n in 0..10 {
            notes.keep(notes.heard(), n, n % 3);
        }
        notes.wipe_where(|_, &rest| rest == 0);
        assert_eq!((notes.len(), notes.get(&3), notes.get(&4)), (6, None, Some(1)));
        notes.wipe_all();
        assert!(notes.is_empty());
        let before = notes.heard();
        notes.sleep();
        assert!(!notes.keep(notes.heard(), 1, 1));
        notes.wake_up();
        assert!(!notes.keep(before, 1, 1)); // he has slept through a ring
        assert!(notes.keep(notes.heard(), 1, 1));
    }
}

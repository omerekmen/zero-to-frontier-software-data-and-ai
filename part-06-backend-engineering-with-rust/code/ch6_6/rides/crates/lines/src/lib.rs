//! A box of open lines. Whoever needs one takes it out, and puts it back when he is done.
//!
//! To open a line takes longer than to ask a question. And for every line, the database keeps a
//! process of its own. So there are only a few lines, and they stay open.

use line::{Fault, Line, Place, State};
use std::error::Error;
use std::fmt;
use std::ops::{Deref, DerefMut};
use std::sync::{Condvar, Mutex, MutexGuard};
use std::time::{Duration, Instant};

/// The box.
#[derive(Debug)]
pub struct Lines {
    place: Place,
    most: usize,
    inside: Mutex<Inside>,
    somebody_is_back: Condvar,
}

#[derive(Debug, Default)]
struct Inside {
    free: Vec<Line>,
    open: usize, // in the box, or in somebody's hand
}

/// Why does somebody get no line?
#[derive(Debug)]
pub enum NoLine {
    /// All of them are in somebody's hand, and nobody has come back in time.
    TooLate,
    /// The database does not open one.
    Fault(Fault),
}

impl fmt::Display for NoLine {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::TooLate => f.write_str("nobody has brought a line back in time"),
            Self::Fault(why) => why.fmt(f),
        }
    }
}

impl Error for NoLine {}

impl Lines {
    /// A box for so many lines. It is still empty.
    #[must_use]
    pub fn new(place: Place, most: usize) -> Self {
        Self { place, most, inside: Mutex::default(), somebody_is_back: Condvar::new() }
    }

    /// Takes a line out of the box. If it is empty, we open a new one, or we wait until somebody comes
    /// back. But nobody waits longer than his patience.
    ///
    /// # Errors
    /// See [`NoLine`].
    pub fn take(&self, patience: Duration) -> Result<Borrowed<'_>, NoLine> {
        let until = Instant::now() + patience;
        let mut inside = self.inside();
        loop {
            if let Some(line) = inside.free.pop() {
                return Ok(Borrowed { line: Some(line), lines: self });
            }
            if inside.open < self.most {
                inside.open += 1; // this place is ours now
                drop(inside); // to open a line takes time, and meanwhile, others can come back
                let mut ours = Borrowed { line: None, lines: self };
                ours.line = Some(Line::open(&self.place).map_err(NoLine::Fault)?);
                return Ok(ours);
            }
            let left = until.saturating_duration_since(Instant::now());
            if left.is_zero() {
                return Err(NoLine::TooLate);
            }
            let woken = self.somebody_is_back.wait_timeout(inside, left);
            inside = woken.expect("nobody falls over while he holds the box").0;
        }
    }

    /// How many lines are open, and how many of them are in the box?
    #[must_use]
    pub fn open_and_free(&self) -> (usize, usize) {
        let inside = self.inside();
        (inside.open, inside.free.len())
    }

    fn inside(&self) -> MutexGuard<'_, Inside> {
        self.inside.lock().expect("nobody falls over while he holds the box")
    }
}

/// A line in somebody's hand. When he lets go of it, it goes back into the box by itself.
#[derive(Debug)]
pub struct Borrowed<'a> {
    line: Option<Line>,
    lines: &'a Lines,
}

impl Drop for Borrowed<'_> {
    fn drop(&mut self) {
        // Is it clean? Whoever comes next must not find himself in the middle of something.
        let clean = self.line.take().filter(|line| line.state() == State::Free);
        let mut inside = self.lines.inside();
        match clean {
            Some(line) => inside.free.push(line),
            None => inside.open -= 1, // it is closed, and there is room for a new one
        }
        drop(inside);
        self.lines.somebody_is_back.notify_one();
    }
}

impl Deref for Borrowed<'_> {
    type Target = Line;

    fn deref(&self) -> &Line {
        self.line.as_ref().expect("it is in our hand until we let go of it")
    }
}

impl DerefMut for Borrowed<'_> {
    fn deref_mut(&mut self) -> &mut Line {
        self.line.as_mut().expect("it is in our hand until we let go of it")
    }
}

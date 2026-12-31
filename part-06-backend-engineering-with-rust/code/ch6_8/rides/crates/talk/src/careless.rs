//! The mistake of this chapter, so that we can look at it. Do not build this into a house.

use crate::{Answer, Cut, command};
use std::path::PathBuf;
use std::sync::{Mutex, PoisonError};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::UnixStream;

/// A box of lines. Everybody takes one, asks, waits for the answer, and puts it back. This is fine,
/// as long as nobody goes home in the middle.
#[derive(Debug)]
pub struct Careless {
    door: PathBuf,
    lines: Mutex<Vec<Phone>>,
}

/// A line, and whatever has come in on it that nobody has read yet.
#[derive(Debug)]
struct Phone {
    line: UnixStream,
    come: Vec<u8>,
}

/// A line in somebody's hand. Whatever happens, it goes back into the box.
struct Taken<'a> {
    phone: Option<Phone>,
    home: &'a Careless,
}

impl Drop for Taken<'_> {
    fn drop(&mut self) {
        let mut lines = self.home.lines.lock().unwrap_or_else(PoisonError::into_inner);
        lines.extend(self.phone.take()); // here is the mistake: what if an answer is still coming?
    }
}

impl Careless {
    /// An empty box. Whoever finds no line in it opens a new one.
    #[must_use]
    pub fn new(door: PathBuf) -> Self {
        Self { door, lines: Mutex::default() }
    }

    /// Asks something on a line of his own.
    ///
    /// # Errors
    /// [`Cut`]
    pub async fn ask(&self, words: &[&[u8]]) -> Result<Answer, Cut> {
        let old = self.lines.lock().unwrap_or_else(PoisonError::into_inner).pop();
        let phone = match old {
            Some(phone) => phone,
            None => {
                let line = UnixStream::connect(&self.door).await.map_err(|_| Cut)?;
                Phone { line, come: vec![] }
            }
        };
        let mut taken = Taken { phone: Some(phone), home: self };
        let Phone { line, come } = taken.phone.as_mut().ok_or(Cut)?;
        line.write_all(&command(words)).await.map_err(|_| Cut)?;
        loop {
            let mut rest = come.as_slice();
            if let Some(answer) = Answer::read(&mut rest).map_err(|_| Cut)? {
                let read = come.len() - rest.len();
                come.drain(..read);
                return Ok(answer);
            }
            if line.read_buf(come).await.map_err(|_| Cut)? == 0 {
                return Err(Cut);
            }
        }
    }
}

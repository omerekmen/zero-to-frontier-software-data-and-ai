//! Where does a letter end?
//!
//! On a line, signs arrive in pieces of any size. This crate finds out where one letter ends and
//! the next one begins, as the standard for HTTP/1.1 wants it (RFC 9112). If there is any doubt,
//! it does not guess. It knows nothing about umbrellas.

mod answer;
mod head;

pub use answer::{Answer, date};
pub use head::{Body, Head};

use bytes::{Buf, Bytes, BytesMut};
use std::io;
use tokio::io::{AsyncRead, AsyncReadExt, AsyncWrite, AsyncWriteExt};

/// The head of a letter is never longer than this.
pub const LONGEST_HEAD: usize = 8_192;
/// The line in front of a piece is never longer than this.
const LONGEST_SIZE: usize = 128;

/// Why we do not read on.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Unreadable {
    /// The line is dead, in the middle of a letter.
    Torn,
    /// Two readers could understand it in two ways, or it is no letter at all.
    Doubtful(&'static str),
    /// Its head is too long.
    LongHead,
    /// The rest of it is too long.
    LongBody,
    /// It is packed in a way that we do not know.
    Packed,
    /// It is written in another version of the language.
    Version,
}

impl Unreadable {
    /// The number for the other side. If the line is dead, nobody can hear it any more.
    #[must_use]
    pub fn status(self) -> Option<u16> {
        match self {
            Self::Torn => None,
            Self::Doubtful(_) => Some(400),
            Self::LongBody => Some(413),
            Self::LongHead => Some(431),
            Self::Packed => Some(501),
            Self::Version => Some(505),
        }
    }
}

impl From<io::Error> for Unreadable {
    fn from(_: io::Error) -> Self {
        Self::Torn
    }
}

/// One line to a phone, and everything that has arrived on it, but has not been read yet.
#[derive(Debug)]
pub struct Line<S> {
    stream: S,
    table: BytesMut,
}

impl<S: AsyncRead + AsyncWrite + Unpin> Line<S> {
    /// A new line. Nothing lies on the table.
    pub fn new(stream: S) -> Self {
        Self { stream, table: BytesMut::new() }
    }

    /// The line itself. Whoever reads from it here takes signs away from us.
    pub fn stream(&self) -> &S {
        &self.stream
    }

    /// Waits for more signs, and puts them on the table. Whoever is thrown away here loses nothing.
    /// We make room for what is still missing, but never much more than has already arrived.
    async fn more(&mut self, missing: usize) -> Result<(), Unreadable> {
        self.table.reserve(missing.clamp(1_024, 65_536));
        match self.stream.read_buf(&mut self.table).await? {
            0 => Err(Unreadable::Torn),
            _ => Ok(()),
        }
    }

    /// Waits until the first sign of the next letter is here. If the other side hangs up, there is
    /// no next letter, and this is no mistake.
    pub async fn begins(&mut self) -> bool {
        loop {
            while self.table.starts_with(b"\r\n") {
                self.table.advance(2); // some old programs send an empty line too many
            }
            if !matches!(self.table.as_ref(), b"" | b"\r") {
                return true;
            }
            if self.more(0).await.is_err() {
                return false;
            }
        }
    }

    /// The head of the next letter: everything up to the empty line.
    ///
    /// # Errors
    /// See [`Unreadable`].
    pub async fn head(&mut self) -> Result<Head, Unreadable> {
        if !self.begins().await {
            return Err(Unreadable::Torn);
        }
        loop {
            let end = find(&self.table, b"\r\n\r\n");
            let seen = end.unwrap_or(self.table.len());
            head::no_doubt_yet(&self.table[..seen.min(LONGEST_HEAD + 3)])?;
            match end {
                Some(end) if end <= LONGEST_HEAD => {
                    let head = self.table.split_to(end + 4);
                    return head::read(&head[..end]);
                }
                None if seen <= LONGEST_HEAD + 3 => self.more(0).await?, // half a mark can be here
                _ => return Err(Unreadable::LongHead),
            }
        }
    }

    /// The rest of the letter, if it is not longer than this.
    ///
    /// # Errors
    /// See [`Unreadable`]. After a mistake, nobody knows where the next letter begins.
    pub async fn body(&mut self, head: &Head, longest: usize) -> Result<Bytes, Unreadable> {
        if head.body.is_longer_than(longest) {
            return Err(Unreadable::LongBody);
        }
        if head.asks_first && self.table.is_empty() {
            self.stream.write_all(b"HTTP/1.1 100 Continue\r\n\r\n").await?;
        }
        match head.body {
            Body::Nothing => Ok(Bytes::new()),
            Body::Counted(count) => self.take(count).await,
            Body::InPieces => self.pieces(longest).await,
        }
    }

    /// Exactly so many signs.
    async fn take(&mut self, count: usize) -> Result<Bytes, Unreadable> {
        while self.table.len() < count {
            self.more(count - self.table.len()).await?;
        }
        Ok(self.table.split_to(count).freeze())
    }

    /// Everything up to the end of this line, without the end itself.
    async fn row(&mut self, longest: usize) -> Result<Bytes, Unreadable> {
        loop {
            if let Some(end) = find(&self.table, b"\r\n") {
                let row = self.table.split_to(end).freeze();
                self.table.advance(2);
                return if end > longest { Err(TOO_MUCH) } else { Ok(row) };
            }
            if self.table.len() > longest + 1 {
                return Err(TOO_MUCH);
            }
            self.more(0).await?;
        }
    }

    /// Piece after piece. In front of each of them stands how long it is, and the last one is empty.
    async fn pieces(&mut self, longest: usize) -> Result<Bytes, Unreadable> {
        let mut body = BytesMut::new();
        loop {
            let size = head::size(&self.row(LONGEST_SIZE).await?)?;
            if size == 0 {
                break;
            }
            if size > longest - body.len() {
                return Err(Unreadable::LongBody);
            }
            body.extend_from_slice(&self.take(size).await?);
            if self.take(2).await?.as_ref() != b"\r\n" {
                return Err(Unreadable::Doubtful("a piece is not as long as it says"));
            }
        }
        let mut left = LONGEST_HEAD; // after the last piece, a few more fields may follow
        loop {
            let row = self.row(left).await?;
            if row.is_empty() {
                return Ok(body.freeze());
            }
            head::field(&row)?;
            left = left.saturating_sub(row.len() + 2);
        }
    }

    /// Writes the answer, in one go.
    ///
    /// # Errors
    /// If the line is dead.
    pub async fn answer(&mut self, answer: &Answer<'_>) -> io::Result<()> {
        self.stream.write_all(&answer.signs()).await
    }

    /// The last answer is written. If the other side is still talking, we let it finish, but we do
    /// not listen. Without this, the system would tear the line, and our answer would be lost.
    pub async fn goodbye(mut self) {
        let _ = self.stream.shutdown().await;
        loop {
            self.table.clear();
            if self.more(0).await.is_err() {
                return;
            }
        }
    }
}

const TOO_MUCH: Unreadable = Unreadable::Doubtful("a line in front of a piece is too long");

/// Where does this row of signs begin? The compiler knows how long it is, and compares all of it in
/// one step.
fn find<const N: usize>(table: &[u8], signs: &[u8; N]) -> Option<usize> {
    table.array_windows().position(|here| here == signs)
}

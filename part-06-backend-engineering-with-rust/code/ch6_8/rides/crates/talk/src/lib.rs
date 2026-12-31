//! A line to Redis by hand, and everybody in the house talks on it at the same time.
//!
//! Redis gives its answers in the order of the questions. So we only have to know who has asked
//! first, and nobody has to wait until it is his turn to talk.

mod careless;
mod words;

pub use careless::Careless;
pub use words::{Answer, command};

use std::collections::VecDeque;
use std::io;
use std::path::Path;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::UnixStream;
use tokio::sync::{mpsc, oneshot};

/// So many letters may lie on the table. Then whoever wants to ask has to wait.
const TABLE: usize = 1_024;

/// A question, and who wants to have the answer.
struct Letter {
    told: Vec<u8>,
    tell: oneshot::Sender<Answer>,
}

/// One line for everybody. Whoever has a copy can ask.
#[derive(Debug, Clone)]
pub struct Line {
    table: mpsc::Sender<Letter>,
}

/// The line is cut. Perhaps Redis has heard the question, and perhaps it has not.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Cut;

impl Line {
    /// Opens a line to a Redis on this computer. A task of its own looks after it.
    ///
    /// # Errors
    /// If nobody is at home.
    pub async fn open(door: &Path) -> io::Result<Self> {
        let phone = UnixStream::connect(door).await?;
        let (table, letters) = mpsc::channel(TABLE);
        tokio::spawn(serve(phone, letters));
        Ok(Self { table })
    }

    /// Asks something, such as `["GET", "hotel"]`.
    ///
    /// # Errors
    /// [`Cut`]
    pub async fn ask(&self, words: &[&[u8]]) -> Result<Answer, Cut> {
        let (tell, answer) = oneshot::channel();
        self.table.send(Letter { told: command(words), tell }).await.map_err(|_| Cut)?;
        answer.await.map_err(|_| Cut)
    }
}

/// Sends out whatever lies on the table, all of it at once, and gives every answer to the one who
/// has waited longest. When this ends, everybody who still waits hears that the line is cut.
async fn serve(mut phone: UnixStream, mut letters: mpsc::Receiver<Letter>) -> io::Result<()> {
    let mut waiting: VecDeque<oneshot::Sender<Answer>> = VecDeque::new();
    let (mut hand, mut out, mut come) = (vec![], vec![], Vec::with_capacity(64 << 10));
    loop {
        tokio::select! {
            many = letters.recv_many(&mut hand, TABLE) => {
                if many == 0 {
                    return Ok(()); // nobody needs this line any more
                }
                out.clear();
                for Letter { told, tell } in hand.drain(..) {
                    out.extend(told);
                    waiting.push_back(tell);
                }
                phone.write_all(&out).await?;
            }
            more = phone.read_buf(&mut come) => {
                if more? == 0 {
                    return Err(io::ErrorKind::UnexpectedEof.into());
                }
                let mut rest = come.as_slice();
                while let Some(answer) = Answer::read(&mut rest)? {
                    let next = waiting.pop_front().ok_or(io::ErrorKind::InvalidData)?;
                    let _ = next.send(answer); // perhaps he has gone home. But it was his answer
                }
                let read = come.len() - rest.len();
                come.drain(..read);
            }
        }
    }
}

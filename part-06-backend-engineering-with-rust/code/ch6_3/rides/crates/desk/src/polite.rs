//! A line that says goodbye.
//!
//! If a program closes a line while signs are still coming in, the system tears it. Whoever is
//! still writing on the other side then only sees that the line is dead, and most programs do not
//! look whether an answer has arrived before. So whoever has said his last word has to listen for
//! a while. hyper does not do this by itself.

use crate::LETTER;
use std::io::{self, IoSlice};
use std::pin::Pin;
use std::task::{Context, Poll, ready};
use std::time::Duration;
use tokio::io::{AsyncRead, AsyncWrite, ReadBuf};
use tokio::net::TcpStream;
use tokio::time::{Instant, Sleep, sleep};

/// If nothing comes for so long, nobody is talking any more.
const SILENT: Duration = Duration::from_secs(1);

/// A line to a phone. At the end it lets the other side finish.
#[derive(Debug)]
pub struct Polite {
    line: TcpStream,
    rude: bool,
    goodbye: Option<Goodbye>,
}

/// We have said our last word. How long do we listen?
#[derive(Debug)]
struct Goodbye {
    silence: Pin<Box<Sleep>>,
    at_most: Instant,
}

impl Polite {
    /// Around this line. With `RUDE` in the environment, it slams the door as everybody else does.
    /// This is only there to show what happens then.
    #[must_use]
    pub fn new(line: TcpStream) -> Self {
        Self { line, rude: std::env::var_os("RUDE").is_some(), goodbye: None }
    }
}

impl AsyncRead for Polite {
    fn poll_read(
        mut self: Pin<&mut Self>,
        turn: &mut Context<'_>,
        into: &mut ReadBuf<'_>,
    ) -> Poll<io::Result<()>> {
        Pin::new(&mut self.line).poll_read(turn, into)
    }
}

impl AsyncWrite for Polite {
    fn poll_write(
        mut self: Pin<&mut Self>,
        turn: &mut Context<'_>,
        signs: &[u8],
    ) -> Poll<io::Result<usize>> {
        Pin::new(&mut self.line).poll_write(turn, signs)
    }

    fn poll_write_vectored(
        mut self: Pin<&mut Self>,
        turn: &mut Context<'_>,
        signs: &[IoSlice<'_>],
    ) -> Poll<io::Result<usize>> {
        Pin::new(&mut self.line).poll_write_vectored(turn, signs)
    }

    fn is_write_vectored(&self) -> bool {
        self.line.is_write_vectored()
    }

    fn poll_flush(mut self: Pin<&mut Self>, turn: &mut Context<'_>) -> Poll<io::Result<()>> {
        Pin::new(&mut self.line).poll_flush(turn)
    }

    /// We have nothing more to say. Now we listen until the other side has nothing more to say.
    fn poll_shutdown(mut self: Pin<&mut Self>, turn: &mut Context<'_>) -> Poll<io::Result<()>> {
        let me = &mut *self;
        if me.goodbye.is_none() {
            ready!(Pin::new(&mut me.line).poll_shutdown(turn))?;
            if me.rude {
                return Poll::Ready(Ok(()));
            }
        }
        let goodbye = me.goodbye.get_or_insert_with(|| Goodbye {
            silence: Box::pin(sleep(SILENT)),
            at_most: Instant::now() + LETTER,
        });
        let mut away = [0; 8_192];
        while goodbye.silence.as_mut().poll(turn).is_pending() {
            let mut away = ReadBuf::new(&mut away);
            ready!(Pin::new(&mut me.line).poll_read(turn, &mut away))?;
            if away.filled().is_empty() {
                break; // the other side has hung up, too
            }
            goodbye.silence.as_mut().reset(goodbye.at_most.min(Instant::now() + SILENT));
        }
        Poll::Ready(Ok(()))
    }
}

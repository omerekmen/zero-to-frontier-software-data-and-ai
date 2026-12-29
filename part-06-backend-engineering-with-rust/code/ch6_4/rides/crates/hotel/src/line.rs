//! A line to the house, and it counts every sign.

use axum::body::Body;
use axum::http::{Request, Response};
use hyper::body::Incoming;
use hyper::client::conn::{http1, http2};
use hyper_util::rt::{TokioExecutor, TokioIo};
use std::future::poll_fn;
use std::io;
use std::pin::Pin;
use std::str::FromStr;
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::task::{Context, Poll};
use tokio::io::{AsyncRead, AsyncWrite, ReadBuf};
use tokio::net::TcpStream;
use tower::Service;

/// What do we speak, and on which kind of line?
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Language {
    Json1,
    Json2,
    Grpc,
}

impl FromStr for Language {
    type Err = io::Error;

    fn from_str(word: &str) -> io::Result<Self> {
        match word {
            "json1" => Ok(Self::Json1),
            "json2" => Ok(Self::Json2),
            "grpc" => Ok(Self::Grpc),
            _ => Err(io::Error::other("json1, json2 or grpc")),
        }
    }
}

/// So many signs have gone there, and so many have come back.
#[derive(Debug, Clone, Default)]
pub struct Counts(Arc<(AtomicU64, AtomicU64)>);

impl Counts {
    pub fn now(&self) -> (u64, u64) {
        (self.0.0.load(Relaxed), self.0.1.load(Relaxed))
    }
}

struct Counted(TcpStream, Counts);

impl AsyncRead for Counted {
    fn poll_read(
        mut self: Pin<&mut Self>,
        turn: &mut Context<'_>,
        into: &mut ReadBuf<'_>,
    ) -> Poll<io::Result<()>> {
        let before = into.filled().len();
        let done = Pin::new(&mut self.0).poll_read(turn, into);
        self.1.0.1.fetch_add((into.filled().len() - before) as u64, Relaxed);
        done
    }
}

impl AsyncWrite for Counted {
    fn poll_write(
        mut self: Pin<&mut Self>,
        turn: &mut Context<'_>,
        signs: &[u8],
    ) -> Poll<io::Result<usize>> {
        let done = Pin::new(&mut self.0).poll_write(turn, signs);
        if let Poll::Ready(Ok(count)) = done {
            self.1.0.0.fetch_add(count as u64, Relaxed);
        }
        done
    }

    fn poll_flush(mut self: Pin<&mut Self>, turn: &mut Context<'_>) -> Poll<io::Result<()>> {
        Pin::new(&mut self.0).poll_flush(turn)
    }

    fn poll_shutdown(mut self: Pin<&mut Self>, turn: &mut Context<'_>) -> Poll<io::Result<()>> {
        Pin::new(&mut self.0).poll_shutdown(turn)
    }
}

/// On an old line, one question follows the other. A new one can have many at the same time.
#[derive(Debug, Clone)]
enum Sender {
    Old(Arc<tokio::sync::Mutex<http1::SendRequest<Body>>>),
    New(http2::SendRequest<Body>),
}

#[derive(Debug, Clone)]
pub struct Line {
    pub language: Language,
    sender: Sender,
}

impl Line {
    pub async fn open(language: Language, port: u16, counts: &Counts) -> io::Result<Self> {
        let line = TcpStream::connect(("127.0.0.1", port)).await?;
        line.set_nodelay(true)?;
        let line = TokioIo::new(Counted(line, counts.clone()));
        let sender = if language == Language::Json1 {
            let (sender, line) = http1::handshake(line).await.map_err(io::Error::other)?;
            tokio::spawn(line);
            Sender::Old(Arc::new(tokio::sync::Mutex::new(sender)))
        } else {
            let hands = TokioExecutor::new();
            let (sender, line) = http2::handshake(hands, line).await.map_err(io::Error::other)?;
            tokio::spawn(line);
            Sender::New(sender)
        };
        Ok(Self { language, sender })
    }

    pub async fn send(&self, letter: Request<Body>) -> hyper::Result<Response<Incoming>> {
        match self.sender.clone() {
            Sender::Old(line) => line.lock().await.send_request(letter).await,
            Sender::New(mut line) => {
                poll_fn(|turn| line.poll_ready(turn)).await?;
                line.send_request(letter).await
            }
        }
    }
}

/// So that the client of tonic can use our line.
impl Service<Request<tonic::body::Body>> for &mut Line {
    type Response = Response<Incoming>;
    type Error = hyper::Error;
    type Future = Pin<Box<dyn Future<Output = Result<Self::Response, Self::Error>> + Send>>;

    fn poll_ready(&mut self, _: &mut Context<'_>) -> Poll<Result<(), Self::Error>> {
        Poll::Ready(Ok(()))
    }

    fn call(&mut self, letter: Request<tonic::body::Body>) -> Self::Future {
        let line = self.clone();
        Box::pin(async move { line.send(letter.map(Body::new)).await })
    }
}

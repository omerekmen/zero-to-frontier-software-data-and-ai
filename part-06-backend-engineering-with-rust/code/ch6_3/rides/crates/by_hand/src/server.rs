//! From the first sign to the answer, and all over again on the same line.

use bytes::Bytes;
use desk::{Desk, Health, LETTER, LONGEST_NOTE, LONGEST_PHOTO, Refused, SILENCE, Said};
use letters::{Answer, Body, Head, Line, Unreadable};
use serde::Serialize;
use std::sync::Arc;
use std::time::Instant;
use tokio::net::TcpStream;
use tokio::sync::watch;
use tokio::time::timeout;

const JSON: Option<&str> = Some("application/json");

/// One line. Letters come on it one after the other, and for each of them there is one answer.
pub async fn one_phone(desk: Arc<Desk>, phone: TcpStream, mut closing: watch::Receiver<bool>) {
    let mut line = Line::new(phone);
    loop {
        let begins = tokio::select! {
            begins = timeout(SILENCE, line.begins()) => begins.unwrap_or(false),
            _ = closing.wait_for(|closing| *closing) => false,
        };
        if !begins {
            return;
        }
        let begin = Instant::now();
        let mut letter = Letter { line: &mut line, open: true, only_head: false };
        let reply = match timeout(LETTER, letter.reply(&desk)).await {
            Ok(Ok(reply)) => reply,
            Ok(Err(why)) => match why.status() {
                None => return, // nobody is there any more
                Some(413) => Reply::no(Refused::TooLong),
                Some(status) => Reply { status, ..Reply::no(Refused::Doubtful) },
            },
            Err(_) => Reply::no(Refused::Late),
        };
        let (last, only_head) = (!letter.open || *closing.borrow(), letter.only_head);
        let Reply { status, kind, allow, body } = reply;
        let took = begin.elapsed();
        let answer = Answer { status, kind, allow, body: &body, only_head, last, took };
        if !matches!(timeout(LETTER, line.answer(&answer)).await, Ok(Ok(()))) {
            return;
        }
        if last {
            let _ = timeout(LETTER, line.goodbye()).await;
            return;
        }
    }
}

/// An answer that is not written yet.
struct Reply {
    status: u16,
    kind: Option<&'static str>,
    allow: Option<&'static str>,
    body: Bytes,
}

impl Reply {
    fn json(status: u16, body: &impl Serialize) -> Self {
        let body = serde_json::to_vec(body).unwrap_or_default().into();
        Self { status, kind: JSON, allow: None, body }
    }

    fn no(refused: Refused) -> Self {
        Self::json(refused.status(), &refused.sorry())
    }
}

/// The letter that we are reading. As long as we have not read all of it, nobody can say where
/// the next one begins, and then this line is not open any more.
struct Letter<'a> {
    line: &'a mut Line<TcpStream>,
    open: bool,
    only_head: bool,
}

impl Letter<'_> {
    async fn reply(&mut self, desk: &Desk) -> Result<Reply, Unreadable> {
        self.open = false;
        let head = self.line.head().await?;
        self.open = head.stays && head.body == Body::Nothing;
        self.only_head = head.method == "HEAD";
        let path = head.path.split('?').next().unwrap_or_default();
        let path: Vec<&str> = path.split('/').skip(1).collect();
        let badge = desk::badge(head.field("authorization"));
        let method = if self.only_head { "GET" } else { head.method.as_str() };
        let reply = match (method, path.as_slice()) {
            ("GET", ["health"]) => Ok(Reply::json(200, &Health { ok: true })),
            ("GET", ["things"]) => desk.things(badge).map(|things| Reply::json(200, &things)),
            ("POST", ["things", thing, "bring"]) => {
                let body = self.rest(&head, LONGEST_NOTE).await?;
                bring(desk, badge, thing, &head, &body).await
            }
            ("PUT", ["things", thing, "photo"]) => match number(thing) {
                Ok(thing) if desk.is_hers(badge, thing).is_ok() => {
                    let photo = self.rest(&head, LONGEST_PHOTO).await?;
                    desk.keep_photo(badge, thing, photo).map(|()| Reply::nothing())
                }
                Ok(thing) => desk.is_hers(badge, thing).map(|()| Reply::nothing()),
                Err(no) => Err(no),
            },
            ("GET", ["things", thing, "photo"]) => {
                let photo = number(thing).and_then(|thing| desk.photo(badge, thing));
                photo.map(|body| Reply { status: 200, kind: Some("image/jpeg"), allow: None, body })
            }
            (_, ["health"] | ["things"]) => Ok(Reply::not_here("GET, HEAD")),
            (_, ["things", _, "bring"]) => Ok(Reply::not_here("POST")),
            (_, ["things", _, "photo"]) => Ok(Reply::not_here("GET, HEAD, PUT")),
            _ => Err(Refused::Nothing),
        };
        Ok(reply.unwrap_or_else(Reply::no))
    }

    /// The rest of this letter. After it, the next one may come.
    async fn rest(&mut self, head: &Head, longest: usize) -> Result<Bytes, Unreadable> {
        let rest = self.line.body(head, longest).await?;
        self.open = head.stays;
        Ok(rest)
    }
}

impl Reply {
    fn nothing() -> Self {
        Self { status: 204, kind: None, allow: None, body: Bytes::new() }
    }

    fn not_here(allow: &'static str) -> Self {
        Self { allow: Some(allow), ..Self::no(Refused::Method) }
    }
}

fn number(thing: &str) -> Result<u32, Refused> {
    thing.parse().map_err(|_| Refused::Nothing)
}

async fn bring(
    desk: &Desk,
    badge: &str,
    thing: &str,
    head: &Head,
    body: &[u8],
) -> Result<Reply, Refused> {
    if !desk::is_json(head.field("content-type")) {
        return Err(Refused::Kind);
    }
    Ok(match desk.bring(badge, number(thing)?, desk::note(body)?).await? {
        Said::Now(coming) => Reply::json(201, &coming),
        Said::Before(coming) => Reply::json(200, &coming),
        Said::Working => Reply::json(202, &desk::STILL_WORKING),
    })
}

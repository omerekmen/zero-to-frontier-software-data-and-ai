//! The second door. hyper reads the letters and writes the answers. Which desk they belong to is
//! still our own work.

use bytes::Bytes;
use desk::{Desk, Health, LETTER, LONGEST_NOTE, LONGEST_PHOTO, Polite, Refused, Said};
use http_body_util::{BodyExt, Full, LengthLimitError, Limited};
use hyper::body::{Body, Incoming};
use hyper::header::{ALLOW, AUTHORIZATION, CONTENT_TYPE, HOST, HeaderName, HeaderValue};
use hyper::server::conn::http1;
use hyper::service::service_fn;
use hyper::{HeaderMap, Method, Request, Response, StatusCode};
use hyper_util::rt::{TokioIo, TokioTimer};
use serde::Serialize;
use std::convert::Infallible;
use std::io;
use std::pin::pin;
use std::sync::Arc;
use std::time::Instant;
use tokio::net::TcpStream;
use tokio::sync::watch;
use tokio::time::timeout;

type Answer = Response<Full<Bytes>>;

#[tokio::main]
async fn main() -> io::Result<()> {
    let (desk, door) = desk::open()?;
    desk::welcome(&desk, door, |phone, closing| one_phone(Arc::clone(&desk), phone, closing)).await;
    Ok(())
}

/// One line. hyper finds out where a letter ends, and calls us once for each of them.
async fn one_phone(desk: Arc<Desk>, phone: TcpStream, mut closing: watch::Receiver<bool>) {
    let service = service_fn(move |letter| {
        let desk = Arc::clone(&desk);
        async move {
            let begin = Instant::now();
            let mut reply = if letter.headers().get_all(HOST).iter().count() == 1 {
                let reply = timeout(LETTER, reply(&desk, letter)).await;
                reply.unwrap_or_else(|_| no(Refused::Late))
            } else {
                no(Refused::Doubtful) // the standard wants exactly one house, and hyper leaves it to us
            };
            let took = format!("desk;dur={:.2}", begin.elapsed().as_secs_f64() * 1e3);
            if let Ok(took) = HeaderValue::from_str(&took) {
                reply.headers_mut().insert("server-timing", took);
            }
            Ok::<_, Infallible>(reply)
        }
    });
    let mut line = pin!(
        http1::Builder::new()
            .timer(TokioTimer::new())
            .header_read_timeout(LETTER)
            .serve_connection(TokioIo::new(Polite::new(phone)), service)
    );
    tokio::select! {
        _ = &mut line => return,
        _ = closing.wait_for(|closing| *closing) => {}
    }
    line.as_mut().graceful_shutdown(); // this answer, and no other one
    let _ = line.await;
}

/// Which desk is it for?
async fn reply(desk: &Desk, letter: Request<Incoming>) -> Answer {
    let (head, body) = letter.into_parts();
    let path: Vec<&str> = head.uri.path().split('/').skip(1).collect();
    let badge = desk::badge(field(&head.headers, AUTHORIZATION));
    let method = if head.method == Method::HEAD { Method::GET } else { head.method };
    let reply = match (method, path.as_slice()) {
        (Method::GET, ["health"]) => Ok(json(200, &Health { ok: true })),
        (Method::GET, ["things"]) => desk.things(badge).map(|things| json(200, &things)),
        (Method::POST, ["things", thing, "bring"]) => {
            bring(desk, badge, thing, &head.headers, body).await
        }
        (Method::PUT, ["things", thing, "photo"]) => keep_photo(desk, badge, thing, body).await,
        (Method::GET, ["things", thing, "photo"]) => {
            let photo = number(thing).and_then(|thing| desk.photo(badge, thing));
            photo.map(|photo| with(200, CONTENT_TYPE, "image/jpeg", photo))
        }
        (_, ["health"] | ["things"]) => Ok(not_here("GET, HEAD")),
        (_, ["things", _, "bring"]) => Ok(not_here("POST")),
        (_, ["things", _, "photo"]) => Ok(not_here("GET, HEAD, PUT")),
        _ => Err(Refused::Nothing),
    };
    reply.unwrap_or_else(no)
}

async fn bring(
    desk: &Desk,
    badge: &str,
    thing: &str,
    fields: &HeaderMap,
    body: Incoming,
) -> Result<Answer, Refused> {
    let body = rest(body, LONGEST_NOTE).await?;
    if !desk::is_json(field(fields, CONTENT_TYPE)) {
        return Err(Refused::Kind);
    }
    Ok(match desk.bring(badge, number(thing)?, desk::note(&body)?).await? {
        Said::Now(coming) => json(201, &coming),
        Said::Before(coming) => json(200, &coming),
        Said::Working => json(202, &desk::STILL_WORKING),
    })
}

async fn keep_photo(
    desk: &Desk,
    badge: &str,
    thing: &str,
    body: Incoming,
) -> Result<Answer, Refused> {
    let thing = number(thing)?;
    desk.is_hers(badge, thing)?; // before we read two million signs
    desk.keep_photo(badge, thing, rest(body, LONGEST_PHOTO).await?)?;
    let mut nothing = Response::new(Full::default());
    *nothing.status_mut() = StatusCode::NO_CONTENT;
    Ok(nothing)
}

/// The rest of the letter, if it is not longer than this.
async fn rest(body: Incoming, longest: usize) -> Result<Bytes, Refused> {
    if body.size_hint().lower() > longest as u64 {
        return Err(Refused::TooLong); // it says so itself, and we need not read it
    }
    match Limited::new(body, longest).collect().await {
        Ok(rest) => Ok(rest.to_bytes()),
        Err(why) if why.is::<LengthLimitError>() => Err(Refused::TooLong),
        Err(_) => Err(Refused::NoJson), // the line is dead, or a piece makes no sense
    }
}

fn field(fields: &HeaderMap, name: HeaderName) -> Option<&str> {
    fields.get(name).and_then(|value| value.to_str().ok())
}

fn number(thing: &str) -> Result<u32, Refused> {
    thing.parse().map_err(|_| Refused::Nothing)
}

fn with(status: u16, name: HeaderName, value: &'static str, body: Bytes) -> Answer {
    let mut answer = Response::new(Full::new(body));
    *answer.status_mut() =
        StatusCode::from_u16(status).unwrap_or(StatusCode::INTERNAL_SERVER_ERROR);
    answer.headers_mut().insert(name, HeaderValue::from_static(value));
    answer
}

fn json(status: u16, body: &impl Serialize) -> Answer {
    let body = serde_json::to_vec(body).unwrap_or_default();
    with(status, CONTENT_TYPE, "application/json", body.into())
}

fn no(refused: Refused) -> Answer {
    json(refused.status(), &refused.sorry())
}

fn not_here(allow: &'static str) -> Answer {
    let mut answer = no(Refused::Method);
    answer.headers_mut().insert(ALLOW, HeaderValue::from_static(allow));
    answer
}

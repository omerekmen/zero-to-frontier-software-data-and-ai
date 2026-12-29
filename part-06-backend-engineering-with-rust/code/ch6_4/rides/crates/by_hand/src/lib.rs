//! One function of the second language, without a library for it.
//!
//! gRPC is a `POST` over HTTP/2, five signs in front of every message, and a last word that comes
//! after the letter. There is not more to it.

use axum::Router;
use axum::body::{Body, Bytes};
use axum::extract::State;
use axum::http::header::{AUTHORIZATION, CONTENT_TYPE};
use axum::http::{HeaderMap, HeaderName, HeaderValue};
use axum::response::{IntoResponse, Response};
use axum::routing::post;
use counter::{Counter, Item};
use http_body_util::{BodyExt, Full};
use std::str::from_utf8;
use std::sync::Arc;
use wire::{Broken, Fields, Is, Message, open};
use words::{Cents, Thing};

const GRPC: HeaderValue = HeaderValue::from_static("application/grpc");
const STATUS: HeaderName = HeaderName::from_static("grpc-status");
const MESSAGE: HeaderName = HeaderName::from_static("grpc-message");

/// The door, with only one function.
pub fn door(counter: Arc<Counter>) -> Router {
    Router::new().route("/rides.lost.v1.LostThings/GetThing", post(get_thing)).with_state(counter)
}

/// The number on the envelope is always 200, even if there is nothing here. What has really
/// happened is said at the end, because a stream only knows it at the end.
async fn get_thing(
    State(counter): State<Arc<Counter>>,
    head: HeaderMap,
    letter: Bytes,
) -> Response {
    match find(&counter, &head, &letter) {
        Ok(item) => {
            let last_word = HeaderMap::from_iter([(STATUS, HeaderValue::from_static("0"))]);
            let letter = Full::new(Bytes::from(written(&item).envelope()));
            let letter = letter.with_trailers(async { Some(Ok(last_word)) });
            ([(CONTENT_TYPE, GRPC)], Body::new(letter)).into_response()
        }
        // There is no letter, so the last word comes at once.
        Err(No(code, why)) => {
            let why = HeaderValue::from_static(why);
            [(CONTENT_TYPE, GRPC), (STATUS, code.into()), (MESSAGE, why)].into_response()
        }
    }
}

/// One of the sixteen numbers, and a sentence for people.
struct No(u16, &'static str);

impl From<Broken> for No {
    fn from(Broken: Broken) -> Self {
        Self(13, "we cannot read this")
    }
}

/// `GetThingRequest` has only one field: 1, the number of the thing.
fn find(counter: &Counter, head: &HeaderMap, mut letter: &[u8]) -> Result<Item, No> {
    let badge = head.get(AUTHORIZATION).and_then(|badge| badge.to_str().ok()).unwrap_or_default();
    let caller = counter.who(badge.trim_start_matches("Bearer "));
    let caller = caller.map_err(|no| No(16, no.why().title))?;
    let mut number = "";
    for field in Fields(open(&mut letter, 4 * 1024)?.ok_or(Broken)?) {
        if let (1, Is::Signs(text)) = field? {
            number = from_utf8(text).map_err(|_| Broken)?;
        }
    }
    let nothing = |no: counter::Nothing| No(5, no.why().title);
    let thing = number.parse().ok().filter(|thing: &u32| thing.to_string() == number);
    counter.one(caller, Thing(thing.ok_or(nothing(counter::Nothing))?)).map_err(nothing)
}

/// `GetThingResponse` has only one field, too: 1, the thing. And the thing has five.
fn written(Item { thing, kind, what, day, cents: Cents(amount) }: &Item) -> Message {
    let price = Message::default().number(1, (*amount).into()).text(2, "EUR");
    let thing = Message::default()
        .text(1, &thing.0.to_string())
        .number(2, *kind as u64 + 1) // 0 means that nobody has said anything
        .text(3, what)
        .text(4, &counter::date(*day))
        .message(5, &price);
    Message::default().message(1, &thing)
}

//! The door for programs that speak HTTP and JSON.
//!
//! Look at the handlers. Their arguments say what they want, and their results say what can
//! happen. The paper is made out of nothing else.
//!
//! It comes from chapter 6.4. The handlers wait for their answers now, and there is one new type,
//! [`Or`]. The letters are still the same, and so is the paper.

#[path = "../../../../../ch6_4/rides/crates/rest/src/letters.rs"]
mod letters;

use axum::extract::{FromRequestParts, Path, State};
use axum::http::header::{AUTHORIZATION, CONTENT_TYPE, WWW_AUTHENTICATE};
use axum::http::request::Parts;
use axum::http::{HeaderValue, Method};
use axum::response::{IntoResponse, Response};
use axum::routing::get;
use axum::{Json, Router};
use counter::{Bookmark, Brought, Caller, Counter};
use futures_util::StreamExt;
use letters::{
    Delivery, NotBrought, NotPossible, Nothing, Order, Put, Search, Since, Stranger, Thing, Things,
};
use paper::{
    Asked, Asks, Body, Book, Gives, Letters, Page, Reader, Reason, Refusal, Value, Wrong, refuse,
};
use rules::Given;
use std::sync::Arc;

type Here = State<Arc<Counter>>;

/// What you have left behind.
async fn list(
    State(counter): Here,
    Badge(caller): Badge,
    Asked(search): Asked<Search>,
) -> Result<Json<Things>, Down> {
    Ok(Json(Things::of(counter.list(caller, &search).await?, &search)))
}

/// One thing.
async fn one(
    State(counter): Here,
    Badge(caller): Badge,
    At(thing): At,
) -> Result<Json<Thing>, Or<Nothing>> {
    Ok(Json(counter.one(caller, thing).await?.into()))
}

/// Please bring it home.
async fn bring(
    State(counter): Here,
    Badge(caller): Badge,
    At(thing): At,
    Body(order): Body<Order>,
) -> Result<Put, Or<NotBrought>> {
    let Brought { first, delivery } = counter.bring(caller, thing, order).await?;
    let (working, delivery) = (delivery.state == counter::State::Asked, delivery.into());
    Ok(match (working, first) {
        (true, _) => Put::Working(delivery),
        (false, true) => Put::New(delivery),
        (false, false) => Put::Before(delivery),
    })
}

/// What has become of it?
async fn delivery(
    State(counter): Here,
    Badge(caller): Badge,
    At(thing): At,
) -> Result<Json<Delivery>, Or<Nothing>> {
    Ok(Json(counter.delivery(caller, thing).await?.into()))
}

/// Everything new, as soon as it is there.
async fn news(State(counter): Here, Badge(caller): Badge, GoOn(after): GoOn) -> Letters<Thing> {
    let news = counter.watch(caller, after);
    Letters::new("thing", news.map(|item| (Bookmark::at(&item).to_string(), Thing::from(item))))
}

/// All pages, and the paper about them.
pub fn pages() -> (Router<Arc<Counter>>, Value) {
    let (get, put) = (&Method::GET, &Method::PUT);
    Book::default()
        .page("listThings", get, "/v1/things", "What you have left behind", list)
        .page("getThing", get, "/v1/things/{thing}", "One thing", one)
        .page(
            "bringThing",
            put,
            "/v1/things/{thing}/delivery",
            "Please bring it home. Twice is the same as once",
            bring,
        )
        .page("getDelivery", get, "/v1/things/{thing}/delivery", "What has become of it?", delivery)
        .page("watchThings", get, "/v1/news", "Everything new, as soon as it is there", news)
        .close(TITLE, VERSION, ABOUT)
}

const TITLE: &str = "Rides, lost and found";
const VERSION: &str = "1.0.0";
const ABOUT: &str = "Everything that was left in the cars of your rides. In every answer, new \
    fields may appear at any time, so ignore the ones that you do not know. If something is \
    broken here, every page can also answer with a number from 500 on. Then ask again later.";

/// The whole door. The paper hangs on the wall, and everybody may read it.
pub fn door(counter: Arc<Counter>) -> Router {
    let (router, paper) = pages();
    let paper = paper.to_string();
    let paper = move || async move { ([(CONTENT_TYPE, "application/json")], paper) };
    router
        .route("/v1/openapi.json", get(paper))
        .fallback(async || Nothing::from(counter::Nothing))
        .method_not_allowed_fallback(async || NotPossible::from(letters::Method))
        .with_state(counter)
}

/// The shelf does not answer. Nothing of this gets onto the paper, because it says at the top that
/// every page can answer with such a number.
struct Down;

impl Refusal for Down {
    const REASONS: &'static [Reason] = &[Reason { status: 503, why: counter::Down.why() }];

    fn reason(&self) -> Reason {
        Self::REASONS[0]
    }
}

impl IntoResponse for Down {
    fn into_response(self) -> Response {
        refuse(&self)
    }
}

impl Gives for Down {
    fn gives(_: &mut Page<'_>) {}
}

impl From<counter::Down> for Down {
    fn from(_: counter::Down) -> Self {
        Self
    }
}

/// A no that stands on the paper, or the shelf does not answer.
enum Or<No> {
    No(No),
    Down,
}

impl<No, Ours: Into<No>> From<counter::Or<Ours>> for Or<No> {
    fn from(why: counter::Or<Ours>) -> Self {
        match why {
            counter::Or::No(no) => Self::No(no.into()),
            counter::Or::Down => Self::Down,
        }
    }
}

impl<No: IntoResponse> IntoResponse for Or<No> {
    fn into_response(self) -> Response {
        match self {
            Self::No(no) => no.into_response(),
            Self::Down => Down.into_response(),
        }
    }
}

impl<No: Gives> Gives for Or<No> {
    fn gives(page: &mut Page<'_>) {
        No::gives(page);
    }
}

/// Somebody whose badge we know.
struct Badge(Caller);

impl FromRequestParts<Arc<Counter>> for Badge {
    type Rejection = Response;

    async fn from_request_parts(
        parts: &mut Parts,
        counter: &Arc<Counter>,
    ) -> Result<Self, Response> {
        let badge = parts.headers.get(AUTHORIZATION).and_then(|badge| badge.to_str().ok());
        let badge = badge.and_then(|badge| badge.strip_prefix("Bearer ")).unwrap_or_default();
        counter.who(badge).await.map(Self).map_err(|why| {
            let counter::Or::No(no) = why else { return Down.into_response() };
            let mut answer = Stranger::from(no).into_response();
            answer.headers_mut().insert(WWW_AUTHENTICATE, HeaderValue::from_static("Bearer"));
            answer
        })
    }
}

impl Asks for Badge {
    fn asks(page: &mut Page<'_>) {
        page.badge();
        page.refusals(Stranger::REASONS);
    }
}

/// The number of a thing, in the address.
struct At(words::Thing);

impl<S: Send + Sync> FromRequestParts<S> for At {
    type Rejection = Response;

    async fn from_request_parts(parts: &mut Parts, state: &S) -> Result<Self, Response> {
        let nothing = || Nothing::from(counter::Nothing).into_response();
        let text = Path::<String>::from_request_parts(parts, state).await.map_err(|_| nothing())?;
        let number: u32 = text.parse().map_err(|_| nothing())?;
        // `3`, `03` and `+3` are the same number, but one thing has only one address.
        if number.to_string() == *text { Ok(Self(words::Thing(number))) } else { Err(nothing()) }
    }
}

impl Asks for At {
    fn asks(page: &mut Page<'_>) {
        let text = [("type", "string")].into_iter().collect();
        page.parameter("path", "thing", "The number of the thing", true, &text);
        page.refusals(Nothing::REASONS);
    }
}

/// Where shall we go on? If the line was cut, a browser says it by itself, in a header.
struct GoOn(Option<Bookmark>);

const LAST: &str = "Last-Event-ID";

impl<S: Send + Sync> FromRequestParts<S> for GoOn {
    type Rejection = Response;

    async fn from_request_parts(parts: &mut Parts, state: &S) -> Result<Self, Response> {
        let Asked(place) = Asked::<Since>::from_request_parts(parts, state).await?;
        let last =
            parts.headers.get(LAST).map(|last| last.to_str().map_or(Given::Strange, Given::Text));
        let mut reader = Reader::default();
        let last = reader.may(LAST, last);
        let after = reader.done(Some(last.or(place.after)));
        after.map(Self).map_err(|mistakes| Wrong(mistakes).into_response())
    }
}

impl Asks for GoOn {
    fn asks(page: &mut Page<'_>) {
        Asked::<Since>::asks(page);
        let shape = paper::drawn(<Bookmark as rules::Field>::RULE);
        page.parameter(
            "header",
            LAST,
            "The number of the last letter that you have read",
            false,
            &shape,
        );
    }
}

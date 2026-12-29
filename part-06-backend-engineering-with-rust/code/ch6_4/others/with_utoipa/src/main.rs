//! The REST door, in the way of the popular library. The types make the shapes on the paper. What
//! can happen stands next to every handler, and somebody writes it there by hand.
//!
//! `with_utoipa server FOLDER PORT DAY [BANK]`

use axum::extract::{FromRequestParts, Path, Query, State};
use axum::http::request::Parts;
use axum::http::{StatusCode, header};
use axum::response::{IntoResponse, Response};
use axum::routing::get;
use axum::{Json, Router};
use city::{Bank, Couriers};
use counter::{Bell, Bookmark, Brought, Caller, Counter, Floor, Limit};
use office::Office;
use rules::{Field, Given, Why};
use serde::{Deserialize, Serialize};
use std::sync::Arc;
use std::time::Duration;
use std::{env, io};
use tokio::net::TcpListener;
use tokio::sync::watch;
use utoipa::openapi::security::{Http, HttpAuthScheme, SecurityScheme};
use utoipa::{IntoParams, OpenApi, ToSchema};
use utoipa_axum::router::OpenApiRouter;
use utoipa_axum::routes;
use words::{Cents, Day, Thing as Number};

type Here = State<Arc<Counter>>;

#[derive(Debug, Clone, Copy, Serialize, Deserialize, ToSchema)]
#[serde(rename_all = "snake_case")]
enum Kind {
    Umbrella,
    Wallet,
    Phone,
    Keys,
    Clothes,
    Other,
}

/// Something that was left in a car.
#[derive(Debug, Serialize, ToSchema)]
struct Thing {
    /// Its number. It is a text, because nobody should calculate with it.
    number: String,
    kind: Kind,
    /// What is it, in the words of whoever has found it?
    what: String,
    /// The day on which we found it, such as 2026-12-12.
    found_on: String,
    price: Price,
}

/// Money.
#[derive(Debug, Serialize, ToSchema)]
struct Price {
    /// In the smallest unit, so 720 are 7.20 euros.
    amount: u32,
    /// Three letters, such as EUR.
    currency: &'static str,
}

/// One page of things.
#[derive(Debug, Serialize, ToSchema)]
struct Things {
    things: Vec<Thing>,
    /// The address of the next page. On the last page, it is `null`.
    next: Option<String>,
}

#[derive(Debug, Deserialize, IntoParams)]
struct Search {
    /// Only this kind.
    kind: Option<Kind>,
    /// Do not build this yourself. It is a part of `next`.
    after: Option<String>,
    /// How many on one page? Without it, 20.
    limit: Option<i64>,
}

/// Where shall the courier ring?
#[derive(Debug, Deserialize, ToSchema)]
struct Order {
    /// The name at the bell.
    ring: String,
    /// The floor. 0 is the ground floor.
    floor: Option<i8>,
}

/// Something that is going home.
#[derive(Debug, Serialize, ToSchema)]
struct Delivery {
    thing: String,
    /// First `asked`, and then `on_its_way`.
    state: &'static str,
    price: Price,
    ring: Option<String>,
    floor: Option<i8>,
}

/// It did not work.
#[derive(Debug, Serialize, ToSchema)]
struct Problem {
    r#type: String,
    title: &'static str,
    status: u16,
}

/// What you have left behind
#[utoipa::path(
    get, path = "/v1/things", params(Search), security(("badge" = [])),
    responses(
        (status = 200, description = "One page", body = Things),
        (status = 401, description = "Who are you?", body = Problem),
    )
)]
async fn list(
    State(counter): Here,
    Badge(caller): Badge,
    Query(search): Query<Search>,
) -> Result<Json<Things>, No> {
    let search = counter::Search {
        kind: search.kind.map(|kind| counter::Kind::ALL[kind as usize]),
        after: search.after.map(|after| Bookmark::read(Given::Text(&after))).transpose()?,
        limit: search.limit.map(|limit| Limit::read(Given::Whole(limit))).transpose()?,
    };
    let page = counter.list(caller, &search);
    let next = page.more.then(|| format!("/v1/things?after={}", page.seen));
    Ok(Json(Things { things: page.items.into_iter().map(Thing::from).collect(), next }))
}

/// One thing
#[utoipa::path(
    get, path = "/v1/things/{thing}", params(("thing" = String, Path)), security(("badge" = [])),
    responses(
        (status = 200, description = "The thing", body = Thing),
        (status = 404, description = "There is nothing here", body = Problem),
    )
)]
async fn one(
    State(counter): Here,
    Badge(caller): Badge,
    Path(thing): Path<String>,
) -> Result<Json<Thing>, No> {
    let item = counter.one(caller, number(&thing)?).map_err(|no| No(404, no.why()))?;
    Ok(Json(item.into()))
}

/// Please bring it home. Twice is the same as once
#[utoipa::path(
    put, path = "/v1/things/{thing}/delivery", params(("thing" = String, Path)),
    request_body = Order, security(("badge" = [])),
    responses(
        (status = 201, description = "A courier has it", body = Delivery),
        (status = 401, description = "Who are you?", body = Problem),
        (status = 404, description = "There is nothing here", body = Problem),
    )
)]
async fn bring(
    State(counter): Here,
    Badge(caller): Badge,
    Path(thing): Path<String>,
    Json(order): Json<Order>,
) -> Result<(StatusCode, Json<Delivery>), No> {
    let ring = Bell::read(Given::Text(&order.ring))?;
    let floor = order.floor.map(|floor| Floor::read(Given::Whole(floor.into()))).transpose()?;
    let order = counter::Order { ring, floor };
    let brought = counter.bring(caller, number(&thing)?, order).await;
    let Brought { first, delivery } = brought.map_err(|no| {
        let status = match no {
            counter::NotBrought::Nothing => 404,
            counter::NotBrought::Courier => 409,
            counter::NotBrought::NotStored => 500,
            counter::NotBrought::Full => 503,
        };
        No(status, no.why())
    })?;
    let (state, status) = match (delivery.state, first) {
        (counter::State::Asked, _) => ("asked", StatusCode::ACCEPTED),
        (counter::State::OnItsWay, true) => ("on_its_way", StatusCode::CREATED),
        (counter::State::OnItsWay, false) => ("on_its_way", StatusCode::OK),
    };
    let floor = delivery.order.as_ref().and_then(|order| order.floor).map(Floor::number);
    let ring = delivery.order.map(|order| order.ring.name().to_owned());
    let (thing, price) = (delivery.thing.0.to_string(), delivery.cents.into());
    Ok((status, Json(Delivery { thing, state, price, ring, floor })))
}

impl From<Cents> for Price {
    fn from(Cents(amount): Cents) -> Self {
        Self { amount, currency: "EUR" }
    }
}

impl From<counter::Item> for Thing {
    fn from(item: counter::Item) -> Self {
        let kind = match item.kind {
            counter::Kind::Umbrella => Kind::Umbrella,
            counter::Kind::Wallet => Kind::Wallet,
            counter::Kind::Phone => Kind::Phone,
            counter::Kind::Keys => Kind::Keys,
            counter::Kind::Clothes => Kind::Clothes,
            counter::Kind::Other => Kind::Other,
        };
        let (number, found_on) = (item.thing.0.to_string(), counter::date(item.day));
        Self { number, kind, what: item.what, found_on, price: item.cents.into() }
    }
}

/// A number for the envelope, and the words of the counter.
struct No(u16, Why);

impl From<rules::Fault> for No {
    fn from(_: rules::Fault) -> Self {
        Self(422, rules::WRONG)
    }
}

impl IntoResponse for No {
    fn into_response(self) -> Response {
        let Self(status, Why { word, title }) = self;
        let r#type = format!("https://rides.example/problems/{word}");
        let kind = [(header::CONTENT_TYPE, "application/problem+json")];
        let code = StatusCode::from_u16(status).unwrap_or(StatusCode::INTERNAL_SERVER_ERROR);
        (code, kind, Json(Problem { r#type, title, status })).into_response()
    }
}

fn number(text: &str) -> Result<Number, No> {
    let number = text.parse().ok().filter(|number: &u32| number.to_string() == text);
    number.map(Number).ok_or(No(404, counter::Nothing.why()))
}

struct Badge(Caller);

impl FromRequestParts<Arc<Counter>> for Badge {
    type Rejection = No;

    async fn from_request_parts(parts: &mut Parts, counter: &Arc<Counter>) -> Result<Self, No> {
        let badge = parts.headers.get(header::AUTHORIZATION).and_then(|badge| badge.to_str().ok());
        let badge = badge.and_then(|badge| badge.strip_prefix("Bearer ")).unwrap_or_default();
        counter.who(badge).map(Self).map_err(|no| No(401, no.why()))
    }
}

#[derive(OpenApi)]
#[openapi(info(title = "Rides, lost and found", version = "1.0.0"))]
struct Paper;

fn door(counter: Arc<Counter>) -> Router {
    let (router, mut paper) = OpenApiRouter::with_openapi(Paper::openapi())
        .routes(routes!(list))
        .routes(routes!(one))
        .routes(routes!(bring))
        .split_for_parts();
    let badge = SecurityScheme::Http(Http::new(HttpAuthScheme::Bearer));
    paper.components.get_or_insert_default().add_security_scheme("badge", badge);
    router.route("/v1/openapi.json", get(async || Json(paper))).with_state(counter)
}

#[tokio::main]
async fn main() -> io::Result<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let (folder, port, day, bank) = match args.as_slice() {
        ["server", folder, port, day] => (folder, port, day, "250"),
        ["server", folder, port, day, bank] => (folder, port, day, *bank),
        _ => return Err(io::Error::other("server FOLDER PORT DAY [BANK]")),
    };
    let number = |word: &str| word.parse::<u32>().map_err(io::Error::other);
    let port = u16::try_from(number(port)?).map_err(io::Error::other)?;
    let bank = Bank::new(Duration::from_millis(number(bank)?.into()));
    let couriers = Couriers::new(Duration::from_millis(90), usize::MAX);
    let office = Office::open(folder.as_ref(), Day(number(day)?), bank, couriers)?;
    let (_open, closing) = watch::channel(false);
    let line = TcpListener::bind(("127.0.0.1", port)).await?;
    println!("open at {}", line.local_addr()?);
    axum::serve(line, door(Arc::new(Counter::new(Arc::new(office), closing)))).await
}

//! The pages at the door. They are for our own app and our own web page, and not for the programs of
//! the hotels. So they do not stand on the paper of chapter 6.4.
//!
//! Nothing is decided here. Who somebody is, the porter says, and what he may do stands in `rights`.

mod browser;
mod sorry;

pub use browser::only_from_our_own_pages;

use axum::Json;
use axum::extract::{DefaultBodyLimit, FromRequest, FromRequestParts, Path, Request, State};
use axum::http::header::{AUTHORIZATION, CACHE_CONTROL};
use axum::http::request::Parts;
use axum::http::{HeaderValue, StatusCode};
use axum::middleware::map_response;
use axum::response::{Html, IntoResponse, Response};
use axum::routing::{delete, get, post};
use axum::{Extension, Router};
use browser::Browser;
use porter::passkeys::{PublicKeyCredential, RegisterPublicKeyCredential};
use porter::{Phone, Porter};
use rights::{
    DropKey, Holder, Invite, Leave, Role, SeeColleagues, SeeJournal, Visit, Visitor, Wait,
};
use serde::Deserialize;
use serde::de::DeserializeOwned;
use serde_json::{Value, json};
use sorry::Sorry;
use std::sync::Arc;
use std::time::SystemTime;

type Here = State<Arc<Porter>>;
type Answer = Result<Json<Value>, Sorry>;

/// All pages.
pub fn door(porter: Arc<Porter>) -> Router {
    Router::new()
        .route("/door", get(async || Html(include_str!("door.html"))))
        .route("/v1/door/digits", post(digits))
        .route("/v1/door/question", post(question))
        .route("/v1/door/badge", post(come_in).delete(leave))
        .route("/v1/door/badges", delete(leave_everywhere))
        .route("/v1/me", get(me))
        .route("/v1/me/keys/question", post(new_key_question))
        .route("/v1/me/keys", get(keys).post(new_key))
        .route("/v1/me/keys/{key}", delete(drop_key))
        .route("/v1/me/spares", post(spares))
        .route("/v1/me/wait", post(wait))
        .route("/v1/colleagues", get(colleagues).post(invite))
        .route("/v1/colleagues/{person}", delete(dismiss))
        .route("/v1/visits/{thing}", get(visit))
        .route("/v1/journal", get(journal))
        .layer(DefaultBodyLimit::max(16 * 1024)) // the letter of a key has one or two KiB
        .layer(map_response(nobody_keeps_this))
        .with_state(porter)
}

/// Chapter 6.8 was about notes. Of these answers, nobody may write one.
async fn nobody_keeps_this(mut answer: Response) -> Response {
    answer.headers_mut().insert(CACHE_CONTROL, HeaderValue::from_static("no-store"));
    answer
}

/// What somebody has written to us.
struct Letter<T>(T);

impl<S: Send + Sync, T: DeserializeOwned> FromRequest<S> for Letter<T> {
    type Rejection = Sorry;

    async fn from_request(letter: Request, state: &S) -> Result<Self, Sorry> {
        let read = Json::from_request(letter, state).await;
        read.map(|Json(words)| Self(words)).map_err(|_| Sorry::NotReadable)
    }
}

/// Somebody who stands inside, and the word on his badge.
struct Inside {
    who: Visitor,
    badge: String,
}

impl FromRequestParts<Arc<Porter>> for Inside {
    type Rejection = Sorry;

    async fn from_request_parts(parts: &mut Parts, porter: &Arc<Porter>) -> Result<Self, Sorry> {
        let badge = badge(parts).ok_or(Sorry::WhoAreYou)?;
        let who = porter.who(&badge).await.map_err(|_| Sorry::NotNow)?;
        who.map(|who| Self { who, badge }).ok_or(Sorry::WhoAreYou)
    }
}

fn badge(parts: &Parts) -> Option<String> {
    let badge = parts.headers.get(AUTHORIZATION)?.to_str().ok()?;
    badge.strip_prefix("Bearer ").map(str::to_owned)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Digits {
    phone: String,
}

/// Please send me digits. The answer is always the same.
async fn digits(State(porter): Here, Letter(asks): Letter<Digits>) -> Result<StatusCode, Sorry> {
    let phone = Phone::read(&asks.phone).ok_or(Sorry::NoSuchNumber)?;
    porter.send_digits(&phone).await?;
    Ok(StatusCode::ACCEPTED)
}

/// Please ask me something that I can sign with my key.
async fn question(State(porter): Here) -> Answer {
    let (question, asks) = porter.question().await?;
    Ok(Json(json!({ "question": question, "publicKey": asks.public_key })))
}

/// Five ways to prove who you are.
#[derive(Deserialize)]
#[serde(rename_all = "snake_case", deny_unknown_fields)]
enum Shows {
    Digits { phone: String, digits: String },
    Spare { phone: String, code: String },
    Key { question: String, signed: Box<PublicKeyCredential> },
    Invitation(String),
    Letter(String),
}

/// Here I am. Whoever had a badge before gives it back: after every proof, there is a new one. So a
/// badge that somebody has slipped into her pocket before is worth nothing afterwards.
async fn come_in(
    State(porter): Here,
    browser: Option<Extension<Browser>>,
    parts: Parts,
    Letter(shows): Letter<Shows>,
) -> Result<Response, Sorry> {
    let phone = |phone: &str| Phone::read(phone).ok_or(Sorry::NoSuchNumber);
    let new = match &shows {
        Shows::Digits { phone: number, digits } => {
            porter.with_digits(&phone(number)?, digits).await?
        }
        Shows::Spare { phone: number, code } => porter.with_spare(&phone(number)?, code).await?,
        Shows::Key { question, signed } => porter.with_key(question, signed).await?,
        Shows::Invitation(word) => porter.with_invitation(word).await?,
        Shows::Letter(letter) => porter.with_letter(letter).await?,
    };
    if let Some(old) = badge(&parts) {
        porter.leave(&old).await.map_err(|_| Sorry::NotNow)?;
    }
    let seconds = new.good_for.as_secs();
    Ok(match browser {
        // No script on our page ever sees it, and so no script of a thief on our page does either.
        Some(_) => (browser::cookie(&new.word, seconds), Json(json!({ "good_for": seconds })))
            .into_response(),
        None => Json(json!({ "badge": new.word, "good_for": seconds })).into_response(),
    })
}

/// I go home.
async fn leave(State(porter): Here, inside: Inside) -> Result<Response, Sorry> {
    porter.leave(&inside.badge).await.map_err(|_| Sorry::NotNow)?;
    Ok((browser::cookie("", 0), StatusCode::NO_CONTENT).into_response())
}

/// I go home everywhere.
async fn leave_everywhere(State(porter): Here, inside: Inside) -> Answer {
    let allowed = inside.who.may(Leave, SystemTime::now())?;
    let gone = porter.leave_everywhere(&allowed).await.map_err(|_| Sorry::NotNow)?;
    Ok(Json(json!({ "badges": gone })))
}

/// Who am I here?
async fn me(State(porter): Here, inside: Inside) -> Answer {
    let who = &inside.who;
    let holder = match &who.holder {
        Holder::Person(person) => json!({ "person": person }),
        Holder::Program(program) => json!({ "program": program }),
    };
    let proved = SystemTime::now().duration_since(who.proved).map_or(0, |ago| ago.as_secs());
    Ok(Json(json!({
        "holder": holder,
        "role": who.role.name(),
        "account": who.account.map(|account| account.guest.0),
        "proof": who.proof.name(),
        "proved": proved,
        "keys": porter.wants_a_new_key(who).await?.keys,
        "new_key_from": porter.waits(who).await?.map(|opens| opens.unix_timestamp()),
    })))
}

/// Which keys do I have?
async fn keys(State(porter): Here, inside: Inside) -> Answer {
    let all = porter.keys(&inside.who).await?.into_iter().map(|key| {
        json!({
            "key": key.name,
            "label": key.label,
            "made": key.made.unix_timestamp(),
            "used": key.used.map(|used| used.unix_timestamp()),
        })
    });
    Ok(Json(all.collect()))
}

/// I would like to have a new key.
async fn new_key_question(State(porter): Here, inside: Inside) -> Answer {
    let wish = porter.wants_a_new_key(&inside.who).await?;
    let allowed = inside.who.may(wish, SystemTime::now())?;
    let (question, mut asks) = porter.question_for_a_new_key(&allowed).await?;
    asks["question"] = question.into();
    Ok(Json(asks))
}

/// My phone lies in the river.
async fn drop_key(
    State(porter): Here,
    inside: Inside,
    Path(key): Path<String>,
) -> Result<StatusCode, Sorry> {
    let allowed = inside.who.may(DropKey, SystemTime::now())?;
    let gone = porter.drop_key(&allowed, &inside.badge, &key).await?;
    if gone { Ok(StatusCode::NO_CONTENT) } else { Err(Sorry::Nothing) }
}

/// I have lost everything.
async fn wait(State(porter): Here, inside: Inside) -> Result<StatusCode, Sorry> {
    porter.wait(&inside.who.may(Wait, SystemTime::now())?).await?;
    Ok(StatusCode::ACCEPTED)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Made {
    question: String,
    made: Box<RegisterPublicKeyCredential>,
    label: String,
}

/// Here it is.
async fn new_key(
    State(porter): Here,
    inside: Inside,
    Letter(new): Letter<Made>,
) -> Result<StatusCode, Sorry> {
    let wish = porter.wants_a_new_key(&inside.who).await?;
    let allowed = inside.who.may(wish, SystemTime::now())?;
    porter.new_key(&allowed, &new.question, &new.made, &new.label).await?;
    Ok(StatusCode::CREATED)
}

/// A sheet of paper for a bad day.
async fn spares(State(porter): Here, inside: Inside) -> Answer {
    let wish = porter.wants_a_new_key(&inside.who).await?;
    let allowed = inside.who.may(wish, SystemTime::now())?;
    Ok(Json(json!({ "codes": porter.spares(&allowed).await? })))
}

/// Who works here?
async fn colleagues(State(porter): Here, inside: Inside) -> Answer {
    let allowed = inside.who.may(SeeColleagues, SystemTime::now())?;
    let all = porter.colleagues(&allowed).await?.into_iter().map(|colleague| {
        json!({
            "person": colleague.person,
            "name": colleague.name,
            "role": colleague.role.name(),
            "keys": colleague.keys,
        })
    });
    Ok(Json(all.collect()))
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Somebody {
    name: String,
    role: String,
}

/// Somebody new comes.
async fn invite(State(porter): Here, inside: Inside, Letter(new): Letter<Somebody>) -> Answer {
    let name = new.name.trim();
    if name.is_empty() || name.chars().count() > 80 {
        return Err(Sorry::NotReadable);
    }
    let role = Role::read(&new.role).ok_or(Sorry::NotForYou)?;
    let allowed = inside.who.may(Invite { role }, SystemTime::now())?;
    Ok(Json(json!({ "invitation": porter.invite(&allowed, name).await? })))
}

/// Somebody goes. If he does not work here, there is nobody, whether we know him or not.
async fn dismiss(
    State(porter): Here,
    inside: Inside,
    Path(person): Path<i32>,
) -> Result<StatusCode, Sorry> {
    let done = porter.dismiss(&inside.who, person, SystemTime::now()).await?;
    done.ok_or(Sorry::Nothing)??;
    Ok(StatusCode::NO_CONTENT)
}

/// Where shall I ring? Only the courier who carries it at the moment may know it.
async fn visit(State(porter): Here, inside: Inside, Path(thing): Path<i32>) -> Answer {
    let row = "SELECT ring, floor, courier FROM deliveries WHERE thing = $1";
    let row: Option<(String, Option<i32>, Option<String>)> =
        sqlx::query_as(row).bind(thing).fetch_optional(porter.lines()).await?;
    let (ring, floor, courier) = row.unwrap_or_default();
    // Whether there is no such delivery, or somebody else carries it: he hears the same.
    let allowed = inside.who.may(Visit { carried_by: courier.as_deref() }, SystemTime::now());
    allowed.map_err(|_| Sorry::Nothing)?;
    Ok(Json(json!({ "ring": ring, "floor": floor })))
}

/// What has happened here?
async fn journal(State(porter): Here, inside: Inside) -> Answer {
    let allowed = inside.who.may(SeeJournal, SystemTime::now())?;
    let lines = porter.journal(&allowed).await?.into_iter().map(|line| {
        let at = line.at.unix_timestamp();
        json!({ "at": at, "person": line.person, "what": line.what, "about": line.about })
    });
    Ok(Json(lines.collect()))
}

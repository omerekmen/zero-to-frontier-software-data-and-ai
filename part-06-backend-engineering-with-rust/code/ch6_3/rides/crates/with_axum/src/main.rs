//! The third door. axum finds the desk, and takes out of the letter what this desk needs.

mod slips;

use axum::extract::rejection::JsonRejection;
use axum::extract::{DefaultBodyLimit, Request, State};
use axum::http::{HeaderValue, StatusCode, header};
use axum::middleware::{Next, from_fn};
use axum::response::{IntoResponse, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use desk::{Desk, Health, LETTER, LONGEST_NOTE, LONGEST_PHOTO, Lost, Note, Polite, Refused, Said};
use hyper::server::conn::http1;
use hyper_util::rt::{TokioIo, TokioTimer};
use hyper_util::service::TowerToHyperService;
use slips::{Badge, Hers, No, Number, Photo};
use std::io;
use std::pin::pin;
use std::sync::Arc;
use std::time::Instant;
use tokio::net::TcpStream;
use tokio::sync::watch;
use tower::ServiceBuilder;
use tower_http::timeout::TimeoutLayer;

type Office = State<Arc<Desk>>;

#[tokio::main]
async fn main() -> io::Result<()> {
    let (desk, door) = desk::open()?;
    let house = house(Arc::clone(&desk));
    desk::welcome(&desk, door, |phone, closing| one_phone(house.clone(), phone, closing)).await;
    Ok(())
}

/// Which desk is for which wish, and what lies around all of them?
fn house(desk: Arc<Desk>) -> Router {
    let photo = get(photo).put(keep_photo).layer(DefaultBodyLimit::max(LONGEST_PHOTO));
    Router::new()
        .route("/health", get(async || Json(Health { ok: true })))
        .route("/things", get(things))
        .route("/things/{thing}/bring", post(bring).layer(DefaultBodyLimit::max(LONGEST_NOTE)))
        .route("/things/{thing}/photo", photo)
        .fallback(async || No(Refused::Nothing))
        .method_not_allowed_fallback(async || No(Refused::Method))
        .layer(
            ServiceBuilder::new()
                .layer(from_fn(envelope))
                .layer(TimeoutLayer::with_status_code(StatusCode::REQUEST_TIMEOUT, LETTER)),
        )
        .with_state(desk)
}

async fn things(State(desk): Office, Badge(badge): Badge) -> Result<Json<Vec<Lost>>, No> {
    Ok(Json(desk.things(&badge)?))
}

async fn bring(
    State(desk): Office,
    Badge(badge): Badge,
    Number(thing): Number,
    note: Result<Json<Note>, JsonRejection>,
) -> Result<Response, No> {
    let Json(note) = note?;
    Ok(match desk.bring(&badge, thing, note).await? {
        Said::Now(coming) => (StatusCode::CREATED, Json(coming)).into_response(),
        Said::Before(coming) => Json(coming).into_response(),
        Said::Working => (StatusCode::ACCEPTED, Json(desk::STILL_WORKING)).into_response(),
    })
}

/// The photo comes last. If the thing is not hers, nobody reads it.
async fn keep_photo(
    State(desk): Office,
    Hers { badge, thing }: Hers,
    Photo(photo): Photo,
) -> Result<StatusCode, No> {
    desk.keep_photo(&badge, thing, photo)?;
    Ok(StatusCode::NO_CONTENT)
}

async fn photo(State(desk): Office, Hers { badge, thing }: Hers) -> Result<impl IntoResponse, No> {
    let photo = desk.photo(&badge, thing)?;
    Ok(([(header::CONTENT_TYPE, "image/jpeg")], photo))
}

/// It lies around everything else. The standard wants exactly one house on every envelope, and
/// axum leaves this to us. On the envelope of the answer, we write how long we have needed.
async fn envelope(letter: Request, next: Next) -> Response {
    let begin = Instant::now();
    let mut answer = if letter.headers().get_all(header::HOST).iter().count() == 1 {
        next.run(letter).await
    } else {
        No(Refused::Doubtful).into_response()
    };
    let took = format!("desk;dur={:.2}", begin.elapsed().as_secs_f64() * 1e3);
    if let Ok(took) = HeaderValue::from_str(&took) {
        answer.headers_mut().insert("server-timing", took);
    }
    answer
}

/// One line. `axum::serve` does the same in a single line, but in version 0.8 it has no limit for
/// somebody who writes his letter very slowly.
async fn one_phone(house: Router, phone: TcpStream, mut closing: watch::Receiver<bool>) {
    let mut line = pin!(
        http1::Builder::new()
            .timer(TokioTimer::new())
            .header_read_timeout(LETTER)
            .serve_connection(TokioIo::new(Polite::new(phone)), TowerToHyperService::new(house))
    );
    tokio::select! {
        _ = &mut line => return,
        _ = closing.wait_for(|closing| *closing) => {}
    }
    line.as_mut().graceful_shutdown();
    let _ = line.await;
}

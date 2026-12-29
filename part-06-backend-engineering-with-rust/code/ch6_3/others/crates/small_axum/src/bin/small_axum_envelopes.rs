//! The small house of axum, with more and more envelopes around it. What does one of them cost?
//! `WAY` says how they are written, and how they are put around the house.

use axum::Router;
use axum::extract::Request;
use axum::http::HeaderValue;
use axum::middleware::{Next, from_fn};
use axum::response::Response;
use axum::routing::get;
use std::io;
use tokio::net::TcpListener;
use tower::util::MapResponseLayer;

/// An envelope as a function. Most people write it in this way.
async fn envelope(letter: Request, next: Next) -> Response {
    seen(next.run(letter).await)
}

/// It does nearly nothing: one word on the envelope of the answer.
fn seen(mut answer: Response) -> Response {
    answer.headers_mut().insert("seen", HeaderValue::from_static("yes"));
    answer
}

/// All envelopes in a single `layer`. Each number of them is another type, so we write them down.
macro_rules! together {
    ($house:expr, $one:expr) => {
        match small::envelopes() {
            0 => $house,
            1 => $house.layer($one),
            2 => $house.layer(($one, $one)),
            4 => $house.layer(($one, $one, $one, $one)),
            _ => $house.layer(($one, $one, $one, $one, $one, $one, $one, $one)),
        }
    };
}

#[tokio::main]
async fn main() -> io::Result<()> {
    let house = Router::new().route("/", get(async || small::HELLO));
    let house = match std::env::var("WAY").as_deref() {
        Ok("together") => together!(house, from_fn(envelope)),
        Ok("services") => together!(house, MapResponseLayer::new(seen)),
        _ => (0..small::envelopes()).fold(house, |house, _| house.layer(from_fn(envelope))),
    };
    axum::serve(TcpListener::bind(("127.0.0.1", small::port())).await?, house).await
}

//! The small house of actix-web, with more and more envelopes around it. What does one cost?

use actix_web::body::MessageBody;
use actix_web::dev::{ServiceRequest, ServiceResponse};
use actix_web::http::header::{HeaderName, HeaderValue};
use actix_web::middleware::{Next, from_fn};
use actix_web::{App, Error, HttpServer, web};
use std::io;

/// It does nearly nothing: one word on the envelope of the answer.
async fn envelope(
    letter: ServiceRequest,
    next: Next<impl MessageBody>,
) -> Result<ServiceResponse<impl MessageBody>, Error> {
    let mut answer = next.call(letter).await?;
    let seen = HeaderName::from_static("seen");
    answer.headers_mut().insert(seen, HeaderValue::from_static("yes"));
    Ok(answer)
}

/// Each number of envelopes is another type, so we write them down.
macro_rules! open {
    ($($one:expr),*) => {
        HttpServer::new(|| {
            App::new().route("/", web::get().to(async || small::HELLO))$(.wrap(from_fn($one)))*
        })
        .workers(small::workers())
        .bind(("127.0.0.1", small::port()))?
        .run()
        .await
    };
}

#[actix_web::main]
async fn main() -> io::Result<()> {
    match small::envelopes() {
        0 => open!(),
        1 => open!(envelope),
        2 => open!(envelope, envelope),
        4 => open!(envelope, envelope, envelope, envelope),
        _ => open!(envelope, envelope, envelope, envelope, envelope, envelope, envelope, envelope),
    }
}

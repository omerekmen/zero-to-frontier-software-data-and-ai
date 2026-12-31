//! One house, one port, and two languages. It comes from chapter 6.8. New are the pages at the door,
//! and somebody who looks at every letter that comes out of a browser.

#[path = "../../../../../ch6_4/rides/crates/house/src/line.rs"]
mod line;

use axum::Router;
use axum::extract::Request;
use axum::http::header::HOST;
use axum::http::{StatusCode, Version};
use axum::middleware::{Next, from_fn, from_fn_with_state};
use axum::response::{IntoResponse, Response};
use counter::Counter;
use desk::{GOODBYE, SEATS, manners, told_to_stop};
use office::Office;
use porter::Porter;
use std::pin::pin;
use std::sync::Arc;
use std::time::Duration;
use tokio::net::TcpListener;
use tokio::sync::{Semaphore, watch};
use tokio::time::{sleep, timeout};
use town::Town;

/// All doors behind the same port. The address on the envelope says which one it is.
pub fn house(counter: &Arc<Counter>, town: Arc<Town>, porter: Arc<Porter>) -> Router {
    let (rest, rpc) = (rest::door(Arc::clone(counter)), rpc::door(Arc::clone(counter)));
    rest.merge(rpc)
        .merge(town::door(town))
        .merge(gate::door(Arc::clone(&porter)))
        .layer(from_fn_with_state(porter, gate::only_from_our_own_pages))
        .layer(from_fn(envelope))
}

/// On an old line, the house stands in the field `Host`. On a new one, it belongs to the address.
/// If there are two of them, we do not guess.
async fn envelope(letter: Request, next: Next) -> Response {
    let fields: Vec<_> = letter.headers().get_all(HOST).iter().collect();
    let address = letter.uri().authority().map(|house| house.as_str().as_bytes());
    let clear = match (letter.version(), fields.as_slice()) {
        (Version::HTTP_2, []) => address.is_some(),
        (Version::HTTP_2, [house]) => address == Some(house.as_bytes()),
        (_, houses) => houses.len() == 1,
    };
    if clear { next.run(letter).await } else { StatusCode::BAD_REQUEST.into_response() }
}

/// The loop from chapter 6.3. Whoever calls gets a seat and a task. When somebody has told us to
/// stop, `closing` becomes true. Then nobody comes in any more, whoever listens to our news goes
/// home, and everybody else gets his answer.
pub async fn welcome(
    office: &Arc<Office>,
    town: Arc<Town>,
    porter: Arc<Porter>,
    door: TcpListener,
) {
    let seats = Arc::new(Semaphore::new(SEATS as usize));
    let (close, closing) = watch::channel(false);
    let house = house(&Arc::new(Counter::new(Arc::clone(office), closing.clone())), town, porter);
    let mut stop = pin!(told_to_stop());
    loop {
        let next = async {
            let seat = Arc::clone(&seats).acquire_owned().await;
            (seat, door.accept().await)
        };
        let (seat, phone) = tokio::select! {
            () = &mut stop => break,
            next = next => next,
        };
        match (seat, phone) {
            (Ok(seat), Ok((phone, _))) => {
                manners(&phone);
                let phone = line::one_line(house.clone(), phone, closing.clone());
                tokio::spawn(async move {
                    phone.await;
                    drop(seat);
                });
            }
            _ => sleep(Duration::from_millis(100)).await, // too many open lines. Not for ever
        }
    }
    drop(door);
    close.send_replace(true);
    let quiet = async {
        let _ = seats.acquire_many(SEATS).await;
        office.quiet().await;
    };
    let _ = timeout(GOODBYE, quiet).await;
}

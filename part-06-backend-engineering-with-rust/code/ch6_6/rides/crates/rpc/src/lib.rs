//! The door for programs that speak gRPC.
//!
//! The scribe has made a trait out of the promise. If one of its functions is missing here, or if
//! a field is there that nobody has looked at, this does not compile.
//!
//! It comes from chapter 6.4. The functions wait for their answers now, and each of them can hear
//! that the shelf does not answer.

#[path = "../../../../../ch6_4/rides/crates/rpc/src/letters.rs"]
mod letters;
#[path = "../../../../../ch6_4/rides/crates/rpc/src/refused.rs"]
mod refused;

use axum::Router;
use axum::extract::Request as Letter;
use axum::middleware::{Next, from_fn};
use axum::response::Response as Answer;
use counter::{Bookmark, Brought, Caller, Counter, Down, Or};
use futures_util::{Stream, StreamExt, stream};
use proto::lost_things_server::{LostThings, LostThingsServer, SERVICE_NAME};
use proto::{
    BringThingRequest, BringThingResponse, GetDeliveryRequest, GetDeliveryResponse,
    GetThingRequest, GetThingResponse, ListThingsRequest, ListThingsResponse, WatchThingsRequest,
    WatchThingsResponse,
};
use refused::{not_brought, nothing, stranger, wrong};
use rules::{Given, Reader};
use std::pin::Pin;
use std::sync::Arc;
use std::time::Duration;
use tokio::time::timeout;
use tonic::{Request, Response, Status};
use words::Thing;

/// No question is longer than this.
const LONGEST: usize = 4 * 1024;
/// So long, we work on an answer, even if somebody would wait for a whole day.
const PATIENCE: Duration = Duration::from_secs(10);

/// The whole door. In gRPC, everything is a `POST`, and the address is always the same: first the
/// name of the service, and then the name of the function.
pub fn door(counter: Arc<Counter>) -> Router {
    let service = LostThingsServer::new(Door(counter)).max_decoding_message_size(LONGEST);
    Router::new()
        .route_service(&format!("/{SERVICE_NAME}/{{function}}"), service)
        .layer(from_fn(deadline))
}

struct Door(Arc<Counter>);

impl Door {
    async fn who<T>(&self, request: &Request<T>) -> Result<Caller, Status> {
        let badge = request.metadata().get("authorization").and_then(|badge| badge.to_str().ok());
        let badge = badge.and_then(|badge| badge.strip_prefix("Bearer ")).unwrap_or_default();
        self.0.who(badge).await.map_err(or_down(stranger))
    }
}

#[tonic::async_trait]
impl LostThings for Door {
    async fn list_things(
        &self,
        request: Request<ListThingsRequest>,
    ) -> Result<Response<ListThingsResponse>, Status> {
        let caller = self.who(&request).await?;
        let ListThingsRequest { kind, after, limit } = request.into_inner();
        let mut reader = Reader::default();
        let search = counter::Search {
            kind: reader.may("kind", kind.and_then(letters::word)),
            after: reader.may("after", after.as_deref().map(Given::Text)),
            limit: reader.may("limit", limit.map(|limit| Given::Whole(limit.into()))),
        };
        let search = reader.done(Some(search)).map_err(|mistakes| wrong(&mistakes))?;
        let page = self.0.list(caller, &search).await.map_err(down)?;
        Ok(Response::new(ListThingsResponse {
            things: page.items.into_iter().map(letters::thing).collect(),
            bookmark: page.seen.to_string(),
            more: page.more,
        }))
    }

    async fn get_thing(
        &self,
        request: Request<GetThingRequest>,
    ) -> Result<Response<GetThingResponse>, Status> {
        let caller = self.who(&request).await?;
        let GetThingRequest { thing } = request.into_inner();
        let item = self.0.one(caller, number(&thing)?).await.map_err(or_down(nothing))?;
        Ok(Response::new(GetThingResponse { thing: Some(letters::thing(item)) }))
    }

    async fn bring_thing(
        &self,
        request: Request<BringThingRequest>,
    ) -> Result<Response<BringThingResponse>, Status> {
        let caller = self.who(&request).await?;
        let BringThingRequest { thing, ring, floor } = request.into_inner();
        let thing = number(&thing)?;
        let order = order(&ring, floor).map_err(|mistakes| wrong(&mistakes))?;
        let Brought { first, delivery } =
            self.0.bring(caller, thing, order).await.map_err(or_down(not_brought))?;
        let delivery = Some(letters::delivery(delivery));
        Ok(Response::new(BringThingResponse { delivery, first }))
    }

    async fn get_delivery(
        &self,
        request: Request<GetDeliveryRequest>,
    ) -> Result<Response<GetDeliveryResponse>, Status> {
        let caller = self.who(&request).await?;
        let GetDeliveryRequest { thing } = request.into_inner();
        let thing = number(&thing)?;
        let delivery = self.0.delivery(caller, thing).await.map_err(or_down(nothing))?;
        let delivery = Some(letters::delivery(delivery));
        Ok(Response::new(GetDeliveryResponse { delivery }))
    }

    type WatchThingsStream =
        Pin<Box<dyn Stream<Item = Result<WatchThingsResponse, Status>> + Send>>;

    async fn watch_things(
        &self,
        request: Request<WatchThingsRequest>,
    ) -> Result<Response<Self::WatchThingsStream>, Status> {
        let caller = self.who(&request).await?;
        let WatchThingsRequest { after } = request.into_inner();
        let mut reader = Reader::default();
        let after = reader.may("after", after.as_deref().map(Given::Text));
        let after = reader.done(Some(after)).map_err(|mistakes| wrong(&mistakes))?;
        let news = self.0.watch(caller, after).map(|item| {
            let bookmark = Bookmark::at(&item).to_string();
            Ok(WatchThingsResponse { thing: Some(letters::thing(item)), bookmark })
        });
        // The news only ends if we close. Without this word, the end would look like *that was all*.
        let goodbye = stream::once(async {
            Err(Status::unavailable("we close now, please come back with your bookmark"))
        });
        Ok(Response::new(Box::pin(news.chain(goodbye))))
    }
}

/// The shelf does not answer. In gRPC, this number also means: try it again a little later.
fn down(down: Down) -> Status {
    Status::unavailable(down.why().title)
}

/// A no that stands in the promise, or the shelf does not answer.
fn or_down<No>(say: impl Fn(No) -> Status) -> impl Fn(Or<No>) -> Status {
    move |why| match why {
        Or::No(no) => say(no),
        Or::Down => down(Down),
    }
}

/// One thing has only one number, and `03` is not `3`.
fn number(text: &str) -> Result<Thing, Status> {
    let number = text.parse().ok().filter(|number: &u32| number.to_string() == text);
    number.map(Thing).ok_or_else(|| nothing(counter::Nothing))
}

/// The same order as in the other door. Only what comes in looks different.
fn order(ring: &str, floor: Option<i32>) -> Result<counter::Order, Vec<rules::Mistake>> {
    let mut reader = Reader::default();
    let ring = reader.must("ring", Some(Given::Text(ring)));
    let floor = reader.may("floor", floor.map(|floor| Given::Whole(floor.into())));
    reader.done(ring.map(|ring| counter::Order { ring, floor }))
}

/// Whoever asks says how long he waits. After that, nobody needs our answer any more. tonic does
/// this only in its own server, and we have built ours ourselves.
async fn deadline(letter: Letter, next: Next) -> Answer {
    let asked = letter.headers().get("grpc-timeout").and_then(|time| duration(time.to_str().ok()?));
    let time = asked.map_or(PATIENCE, |asked| asked.min(PATIENCE));
    let late = |_| Status::deadline_exceeded("this has taken too long").into_http();
    timeout(time, next.run(letter)).await.unwrap_or_else(late)
}

/// `250m` are 250 milliseconds: at most eight digits, and then one letter.
fn duration(text: &str) -> Option<Duration> {
    let (digits, unit) = text.split_at_checked(text.len().checked_sub(1)?)?;
    if digits.is_empty() || digits.len() > 8 || !digits.bytes().all(|c| c.is_ascii_digit()) {
        return None;
    }
    let number = digits.parse().ok()?;
    match unit {
        "H" => Some(Duration::from_hours(number)),
        "M" => Some(Duration::from_mins(number)),
        "S" => Some(Duration::from_secs(number)),
        "m" => Some(Duration::from_millis(number)),
        "u" => Some(Duration::from_micros(number)),
        "n" => Some(Duration::from_nanos(number)),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::duration;
    use std::time::Duration;

    #[test]
    fn a_deadline_has_a_number_and_a_letter() {
        assert_eq!(duration("250m"), Some(Duration::from_millis(250)));
        assert_eq!(duration("1H"), Some(Duration::from_secs(3_600)));
        for strange in ["", "m", "250", "+5S", "123456789S", "5é"] {
            assert_eq!(duration(strange), None, "{strange}");
        }
    }
}

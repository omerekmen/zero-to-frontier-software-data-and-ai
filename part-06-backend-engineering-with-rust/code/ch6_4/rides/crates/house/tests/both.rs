//! The same questions in both languages. Whatever comes back has to mean the same.

mod evening;

use axum::Router;
use axum::body::Body;
use axum::http::{Request, StatusCode, Uri};
use counter::{Bookmark, Counter};
use evening::Evening;
use http_body_util::BodyExt;
use proto::lost_things_client::LostThingsClient;
use proto::{
    BringThingRequest, Delivery, GetDeliveryRequest, GetThingRequest, Kind, ListThingsRequest,
    State, Thing,
};
use rules::{Field, Given};
use serde_json::{Value, json};
use std::sync::Arc;
use tokio::sync::watch;
use tonic::Status;
use tonic_types::StatusExt;
use tower::ServiceExt;

const HOTEL: &str = "Bearer hotel-harbour";

/// What somebody has understood, and nobody can see in which language.
#[derive(Debug, PartialEq, Eq)]
enum Heard {
    Things { things: Vec<Value>, more: bool },
    Thing(Value),
    Delivery { delivery: Value, first: Option<bool> },
    No { word: String, mistakes: Vec<(String, String)> },
}

/// One question.
#[derive(Debug, Clone, Copy)]
enum Ask {
    List { kind: Option<&'static str>, after: Option<&'static str>, limit: Option<i32> },
    One(&'static str),
    Bring(&'static str, &'static str, Option<i32>),
    Delivery(&'static str),
}

/// Asks in JSON.
async fn json(house: &Router, badge: &str, ask: Ask) -> Heard {
    let (method, address, letter) = match ask {
        Ask::List { kind, after, limit } => {
            let kind = kind.map(|kind| format!("kind={kind}&")).unwrap_or_default();
            let after = after.map(|after| format!("after={after}&")).unwrap_or_default();
            let limit = limit.map(|limit| format!("limit={limit}")).unwrap_or_default();
            ("GET", format!("/v1/things?{kind}{after}{limit}"), json!(null))
        }
        Ask::One(thing) => ("GET", format!("/v1/things/{thing}"), json!(null)),
        Ask::Bring(thing, ring, floor) => {
            let letter = floor.map_or(json!({"ring": ring}), |n| json!({"ring": ring, "floor": n}));
            ("PUT", format!("/v1/things/{thing}/delivery"), letter)
        }
        Ask::Delivery(thing) => ("GET", format!("/v1/things/{thing}/delivery"), json!(null)),
    };
    let letter = Request::builder()
        .method(method)
        .uri(address)
        .header("host", "rides.example")
        .header("authorization", badge)
        .header("content-type", "application/json")
        .body(Body::from(letter.to_string()))
        .expect("a letter");
    let answer = house.clone().oneshot(letter).await.expect("the house always answers");
    let status = answer.status();
    let letter = answer.into_body().collect().await.expect("a letter").to_bytes();
    let letter: Value = serde_json::from_slice(&letter).expect("JSON");
    let text = |value: &Value| value.as_str().unwrap_or_default().to_owned();
    if !status.is_success() {
        let mistakes = letter["errors"].as_array().expect("a list").iter();
        let mistakes = mistakes.map(|wrong| (text(&wrong["field"]), text(&wrong["code"])));
        let word = text(&letter["type"]).rsplit('/').next().unwrap_or_default().to_owned();
        return Heard::No { word, mistakes: mistakes.collect() };
    }
    match ask {
        Ask::List { .. } => {
            let things = letter["things"].as_array().expect("a list").clone();
            Heard::Things { things, more: letter["next"].is_string() }
        }
        Ask::One(_) => Heard::Thing(letter),
        Ask::Bring(..) => {
            Heard::Delivery { delivery: letter, first: Some(status == StatusCode::CREATED) }
        }
        Ask::Delivery(_) => Heard::Delivery { delivery: letter, first: None },
    }
}

/// A client without a line. It hands its letters directly to the house.
fn client(house: &Router) -> LostThingsClient<Router> {
    LostThingsClient::with_origin(house.clone(), Uri::from_static("http://rides.example"))
}

/// Asks in gRPC.
async fn grpc(house: &Router, badge: &str, ask: Ask) -> Heard {
    fn with<T>(badge: &str, ask: T) -> tonic::Request<T> {
        let mut request = tonic::Request::new(ask);
        request.metadata_mut().insert("authorization", badge.parse().expect("a badge"));
        request
    }
    let mut house = client(house);
    let heard = match ask {
        Ask::List { kind, after, limit } => {
            let kind = kind.map(|kind| kind_of(kind).into());
            let ask = ListThingsRequest { kind, after: after.map(Into::into), limit };
            house.list_things(with(badge, ask)).await.map(|answer| {
                let answer = answer.into_inner();
                let things = answer.things.into_iter().map(thing).collect();
                Heard::Things { things, more: answer.more }
            })
        }
        Ask::One(number) => {
            let ask = with(badge, GetThingRequest { thing: number.into() });
            let answer = house.get_thing(ask).await.map(tonic::Response::into_inner);
            answer.map(|answer| Heard::Thing(thing(answer.thing.expect("a thing"))))
        }
        Ask::Bring(number, ring, floor) => {
            let ask = BringThingRequest { thing: number.into(), ring: ring.into(), floor };
            let answer = house.bring_thing(with(badge, ask)).await.map(tonic::Response::into_inner);
            answer.map(|answer| {
                let delivery = delivery(answer.delivery.expect("a delivery"));
                Heard::Delivery { delivery, first: Some(answer.first) }
            })
        }
        Ask::Delivery(number) => {
            let ask = with(badge, GetDeliveryRequest { thing: number.into() });
            let answer = house.get_delivery(ask).await.map(tonic::Response::into_inner);
            answer.map(|answer| {
                let delivery = delivery(answer.delivery.expect("a delivery"));
                Heard::Delivery { delivery, first: None }
            })
        }
    };
    heard.unwrap_or_else(|status| refused(&status))
}

fn kind_of(word: &str) -> Kind {
    Kind::from_str_name(&format!("KIND_{}", word.to_uppercase())).unwrap_or_default()
}

/// A number becomes a word again, as in JSON.
fn small(name: &str, before: &str) -> String {
    name.trim_start_matches(before).to_lowercase()
}

fn price(price: Option<proto::Price>) -> Value {
    price.map_or(Value::Null, |p| json!({"amount": p.amount, "currency": p.currency}))
}

fn thing(thing: Thing) -> Value {
    let kind = small(thing.kind().as_str_name(), "KIND_");
    json!({"number": thing.number, "kind": kind, "what": thing.what,
           "found_on": thing.found_on, "price": price(thing.price)})
}

fn delivery(delivery: Delivery) -> Value {
    let state = small(State::try_from(delivery.state).expect("a state").as_str_name(), "STATE_");
    json!({"thing": delivery.thing, "state": state, "price": price(delivery.price),
           "ring": delivery.ring, "floor": delivery.floor})
}

fn refused(status: &Status) -> Heard {
    let small = |word: &str| word.to_lowercase();
    let details = status.get_error_details();
    let word = small(&details.error_info().expect("a reason").reason).replace('_', "-");
    let wrong = details.bad_request().map(|bad| bad.field_violations.clone()).unwrap_or_default();
    let mistakes = wrong.into_iter().map(|wrong| (wrong.field, small(&wrong.reason)));
    Heard::No { word, mistakes: mistakes.collect() }
}

fn open(evening: &Evening, couriers: usize) -> (Router, watch::Sender<bool>) {
    let (close, closing) = watch::channel(false);
    let counter = Arc::new(Counter::new(evening.open(5, couriers), closing));
    (house::house(&counter), close)
}

/// Two evenings, so that nobody hears what the other one has done.
async fn both(badge: &str, couriers: usize, asks: &[Ask]) -> Vec<Heard> {
    let (one, two) = (Evening::new(), Evening::new());
    let ((rest, _a), (rpc, _b)) = (open(&one, couriers), open(&two, couriers));
    let mut heard = vec![];
    for &ask in asks {
        let answer = json(&rest, badge, ask).await;
        assert_eq!(answer, grpc(&rpc, badge, ask).await, "{ask:?}");
        heard.push(answer);
    }
    heard
}

fn no(word: &str, mistakes: &[(&str, &str)]) -> Heard {
    let mistakes = mistakes.iter().map(|&(field, code)| (field.to_owned(), code.to_owned()));
    Heard::No { word: word.to_owned(), mistakes: mistakes.collect() }
}

#[tokio::test]
async fn both_languages_show_the_same_things() {
    let all = Ask::List { kind: None, after: None, limit: None };
    let few = Ask::List { kind: None, after: None, limit: Some(4) };
    let hats = Ask::List { kind: Some("clothes"), after: None, limit: Some(3) };
    let heard = both(HOTEL, 9, &[all, few, hats, Ask::One("9")]).await;
    let [Heard::Things { things, more: false }, Heard::Things { more: true, .. }, ..] = &heard[..]
    else {
        panic!("{heard:?}")
    };
    assert_eq!(things.len(), 10);
}

#[tokio::test]
async fn both_languages_bring_a_thing_home() {
    let (bring, again) = (Ask::Bring("5", "Reception", None), Ask::Bring("5", "Nuno", Some(0)));
    let heard = both(HOTEL, 9, &[Ask::Delivery("5"), bring, again, Ask::Delivery("5")]).await;
    assert_eq!(heard[0], no("nothing-here", &[]));
    let of = |heard: &Heard| match heard {
        Heard::Delivery { delivery, first } => (delivery["floor"].clone(), *first),
        other => panic!("{other:?}"),
    };
    assert_eq!(of(&heard[1]), (json!(null), Some(true))); // nobody has said a floor
    assert_eq!(of(&heard[2]), (json!(0), Some(false))); // the ground floor is something else
    assert_eq!(of(&heard[3]), (json!(0), None));
}

#[tokio::test]
async fn both_languages_say_no_with_the_same_words() {
    let list = |after, limit| Ask::List { kind: None, after, limit };
    let asks = [
        (Ask::One("3"), no("nothing-here", &[])), // it belongs to Ana
        (Ask::One("05"), no("nothing-here", &[])),
        (list(None, Some(0)), no("question-is-wrong", &[("limit", "too_low")])),
        (list(None, Some(101)), no("question-is-wrong", &[("limit", "too_high")])),
        (list(Some("page-two"), None), no("question-is-wrong", &[("after", "not_ours")])),
        (Ask::Bring("5", "Reception", Some(41)), no("question-is-wrong", &[("floor", "too_high")])),
        (
            Ask::Bring("5", "", Some(-4)),
            no("question-is-wrong", &[("ring", "too_short"), ("floor", "too_low")]),
        ),
        (Ask::Bring("4", "Reception", None), no("nothing-here", &[])),
    ];
    let heard = both(HOTEL, 9, &asks.each_ref().map(|(ask, _)| *ask)).await;
    for ((ask, wanted), heard) in asks.into_iter().zip(heard) {
        assert_eq!(heard, wanted, "{ask:?}");
    }
    let heard = both("Bearer hotel-castle", 9, &[Ask::One("5")]).await;
    assert_eq!(heard, [no("who-are-you", &[])]);
    let heard = both(HOTEL, 0, &[Ask::Bring("5", "Reception", None)]).await;
    assert_eq!(heard, [no("no-courier", &[])]);
}

/// Only here, the two languages are not the same. In gRPC, a text that nobody has written and an
/// empty text are the same thing. JSON knows the difference.
#[tokio::test]
async fn an_empty_text_and_no_text() {
    let evening = Evening::new();
    let (house, _open) = open(&evening, 9);
    let letter = Request::put("/v1/things/5/delivery")
        .header("host", "rides.example")
        .header("authorization", HOTEL)
        .header("content-type", "application/json")
        .body(Body::from("{}"))
        .expect("a letter");
    let answer = house.clone().oneshot(letter).await.expect("the house always answers");
    let letter = answer.into_body().collect().await.expect("a letter").to_bytes();
    let letter: Value = serde_json::from_slice(&letter).expect("JSON");
    assert_eq!(letter["errors"][0]["code"], "missing");
    let heard = grpc(&house, HOTEL, Ask::Bring("5", "", None)).await;
    assert_eq!(heard, no("question-is-wrong", &[("ring", "too_short")]));
}

/// A bookmark from one door is good for the other one.
#[tokio::test]
async fn a_bookmark_belongs_to_the_house() {
    let evening = Evening::new();
    let (house, _open) = open(&evening, 9);
    let mut rpc = client(&house);
    let mut ask = tonic::Request::new(ListThingsRequest { limit: Some(4), ..Default::default() });
    ask.metadata_mut().insert("authorization", HOTEL.parse().expect("a badge"));
    let page = rpc.list_things(ask).await.expect("a page").into_inner();
    assert!(Bookmark::read(Given::Text(&page.bookmark)).is_ok());
    let letter = Request::get(format!("/v1/things?after={}", page.bookmark))
        .header("host", "rides.example")
        .header("authorization", HOTEL)
        .body(Body::empty())
        .expect("a letter");
    let answer = house.oneshot(letter).await.expect("the house always answers");
    let letter = answer.into_body().collect().await.expect("a letter").to_bytes();
    let letter: Value = serde_json::from_slice(&letter).expect("JSON");
    assert_eq!(letter["things"][0]["number"], "9");
}

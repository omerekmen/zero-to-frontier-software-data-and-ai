//! Whoever reads the answers cannot tell the door by hand from the door with tonic.

use axum::Router;
use axum::body::Body;
use axum::http::{HeaderMap, Request, StatusCode};
use city::{Bank, Couriers};
use counter::Counter;
use http_body_util::BodyExt;
use office::Office;
use std::path::Path;
use std::sync::Arc;
use std::time::Duration;
use std::{env, fs, process};
use tokio::sync::watch;
use tower::ServiceExt;
use wire::Message;
use words::Day;

async fn ask(door: &Router, badge: &str, letter: Vec<u8>) -> (StatusCode, HeaderMap, Vec<u8>) {
    let letter = Request::post("/rides.lost.v1.LostThings/GetThing")
        .header("authorization", badge)
        .header("content-type", "application/grpc")
        .header("te", "trailers")
        .body(Body::from(letter))
        .expect("a letter");
    let answer = door.clone().oneshot(letter).await.expect("the house always answers");
    let (status, mut head) = (answer.status(), answer.headers().clone());
    let letter = answer.into_body().collect().await.expect("a letter");
    head.extend(letter.trailers().cloned().unwrap_or_default());
    (status, head, letter.to_bytes().to_vec())
}

#[tokio::test]
async fn nobody_can_tell_the_two_doors_apart() {
    let folder = env::temp_dir().join(format!("by-hand-{}", process::id()));
    fs::create_dir_all(&folder).expect("there is room for a folder");
    let from = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../evening");
    for file in ["accounts.txt", "trips.txt", "day.log"] {
        fs::copy(from.join(file), folder.join(file)).expect("copied");
    }
    let bank = Bank::new(Duration::ZERO);
    let office = Office::open(&folder, Day(12), bank, Couriers::new(Duration::ZERO, 1));
    let (_open, closing) = watch::channel(false);
    let counter = Arc::new(Counter::new(Arc::new(office.expect("the folder is fine")), closing));
    let (ours, theirs) = (by_hand::door(Arc::clone(&counter)), rpc::door(counter));
    for badge in ["Bearer hotel-harbour", "Bearer ana-17", "Bearer nobody", ""] {
        for number in ["", "1", "3", "5", "05", "9", "14", "15", "99999999999", "a hat"] {
            let letter = Message::default().text(1, number).envelope();
            let (mut ours, mut theirs) =
                (ask(&ours, badge, letter.clone()).await, ask(&theirs, badge, letter).await);
            // tonic writes every space as `%20`. It does not have to, but it may.
            let sentence = theirs.1.remove("grpc-message");
            let sentence = sentence.map(|text| text.to_str().expect("a text").replace("%20", " "));
            assert_eq!(
                ours.1.remove("grpc-message"),
                sentence.map(|text| text.parse().expect("ok"))
            );
            // axum says how long an empty letter is, and tonic says more about a mistake.
            ours.1.remove("content-length");
            theirs.1.remove("grpc-status-details-bin");
            assert_eq!(ours, theirs, "{badge}: {number}");
        }
    }
    let _ = fs::remove_dir_all(&folder);
}

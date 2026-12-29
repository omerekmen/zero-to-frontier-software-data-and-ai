//! Somebody listens to our news, and his line is cut again and again.

mod evening;

use axum::Router;
use axum::body::Body;
use axum::http::{Request, Uri};
use counter::Counter;
use evening::Evening;
use futures_util::StreamExt;
use office::Office;
use proto::WatchThingsRequest;
use proto::lost_things_client::LostThingsClient;
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::watch;
use tokio::time::timeout;
use tonic::Code;
use tower::ServiceExt;
use words::Ride;

const HOTEL: &str = "Bearer hotel-harbour";
const NEW: usize = 200;

/// Two hundred things are found, some of them at the same time, and not all belong to the hotel.
async fn finds(office: Arc<Office>) {
    let mut drivers = tokio::task::JoinSet::new();
    for n in 0..NEW + 50 {
        let (office, ride) = (Arc::clone(&office), if n < NEW { 21 } else { 7 });
        drivers.spawn(async move { office.find(Ride(ride), "lost glove").await.expect("stored") });
        if n % 7 == 0 {
            tokio::time::sleep(Duration::from_millis(1)).await;
        }
    }
    drivers.join_all().await;
}

/// Listens in JSON until he has heard so many things. Then his line is cut.
async fn json(house: &Router, last: &mut Option<String>, most: usize) -> Vec<String> {
    let mut letter = Request::get("/v1/news").header("host", "rides.example");
    letter = letter.header("authorization", HOTEL);
    if let Some(last) = last {
        letter = letter.header("last-event-id", &*last);
    }
    let letter = letter.body(Body::empty()).expect("a letter");
    let answer = house.clone().oneshot(letter).await.expect("the house always answers");
    let mut signs = answer.into_body().into_data_stream();
    let mut heard = vec![];
    while heard.len() < most {
        let signs = signs.next().await.expect("the house is open").expect("no mistake");
        let text = String::from_utf8(signs.to_vec()).expect("a text");
        let field = |name| text.lines().find_map(|line| line.strip_prefix(name));
        let (Some(id), Some(data)) = (field("id: "), field("data: ")) else { continue };
        let thing: serde_json::Value = serde_json::from_str(data).expect("JSON");
        heard.push(thing["number"].as_str().expect("a number").to_owned());
        *last = Some(id.to_owned());
    }
    heard
}

/// The same in gRPC.
async fn grpc(house: &Router, last: &mut Option<String>, most: usize) -> Vec<String> {
    let house =
        LostThingsClient::with_origin(house.clone(), Uri::from_static("http://rides.example"));
    let mut ask = tonic::Request::new(WatchThingsRequest { after: last.clone() });
    ask.metadata_mut().insert("authorization", HOTEL.parse().expect("a badge"));
    let news = { house }.watch_things(ask).await.expect("news").into_inner();
    news.take(most)
        .map(|news| {
            let news = news.expect("no mistake");
            *last = Some(news.bookmark);
            news.thing.expect("a thing").number
        })
        .collect()
        .await
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn a_cut_line_loses_nothing() {
    let evening = Evening::new();
    let office = evening.open(5, 9);
    let (_open, closing) = watch::channel(false);
    let house = house::house(&Arc::new(Counter::new(Arc::clone(&office), closing)));
    let finds = tokio::spawn(finds(office));
    let mut heard = [vec![], vec![]];
    let mut last = [None, None];
    while heard.iter().any(|heard| heard.len() < 10 + NEW) {
        for (language, heard) in heard.iter_mut().enumerate() {
            let most = (heard.len() % 13 + 1).min(10 + NEW - heard.len());
            let last = &mut last[language];
            heard.extend(if language == 0 {
                json(&house, last, most).await
            } else {
                grpc(&house, last, most).await
            });
        }
    }
    finds.await.expect("everything is found");
    let numbers: Vec<u32> = heard[0].iter().map(|n| n.parse().expect("a number")).collect();
    assert!(numbers.is_sorted_by(|a, b| a < b), "nothing comes twice, and the order is right");
    assert_eq!(numbers.len(), 10 + NEW); // the ten that were already there, and the new ones
    assert_eq!(heard[0], heard[1]);
}

/// Nobody may think that there are no more news, only because we go to bed.
#[tokio::test]
async fn whoever_listens_hears_that_we_close() {
    let evening = Evening::new();
    let (close, closing) = watch::channel(false);
    let house = house::house(&Arc::new(Counter::new(evening.open(5, 9), closing)));
    let mut house = LostThingsClient::with_origin(house, Uri::from_static("http://rides.example"));
    let mut ask = tonic::Request::new(WatchThingsRequest::default());
    ask.metadata_mut().insert("authorization", HOTEL.parse().expect("a badge"));
    let mut news = house.watch_things(ask).await.expect("news").into_inner();
    for _ in 0..10 {
        assert!(news.message().await.expect("no mistake").is_some());
    }
    assert!(timeout(Duration::from_millis(50), news.message()).await.is_err()); // now it is silent
    close.send_replace(true);
    let end = news.message().await.expect_err("this is not the end of the news");
    assert_eq!(end.code(), Code::Unavailable);
}

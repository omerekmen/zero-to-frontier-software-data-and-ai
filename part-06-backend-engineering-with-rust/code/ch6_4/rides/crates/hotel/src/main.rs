//! Many programs of many hotels. They only want to know what our two languages cost.
//!
//! `hotel ask LANGUAGE PORT COUNT LIMIT [AFTER]`: one line, and one question after the other. How
//! many signs go there, how many come back, and how many microseconds does it take?
//!
//! `hotel listen LANGUAGE PORT PEOPLE NEWS`: so many people listen. Whenever all of them have heard
//! a piece of news, we say how many signs it was for each of them.
//!
//! The languages are `json1` (JSON on an old line), `json2` (JSON on a new line), and `grpc`.

mod line;

use axum::body::Body;
use axum::http::{Method, Request, Uri};
use futures_util::StreamExt;
use http_body_util::BodyExt;
use line::{Counts, Language, Line};
use proto::lost_things_client::LostThingsClient;
use proto::{ListThingsRequest, WatchThingsRequest};
use serde_json::Value;
use std::time::Instant;
use std::{env, io};
use tokio::sync::mpsc;
use tokio::task::JoinSet;

type Outcome<T> = Result<T, Box<dyn std::error::Error + Send + Sync>>;

const HOUSE: &str = "http://rides.example";

#[tokio::main(flavor = "current_thread")]
async fn main() -> Outcome<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    match args.as_slice() {
        ["ask", language, port, count, limit, after @ ..] => {
            let search = Search { limit: limit.parse()?, after: after.first().copied() };
            ask(language.parse()?, port.parse()?, count.parse()?, search).await
        }
        ["listen", language, port, people, news] => {
            listen(language.parse()?, port.parse()?, people.parse()?, news.parse()?).await
        }
        _ => {
            Err("ask LANGUAGE PORT COUNT LIMIT [AFTER], or listen LANGUAGE PORT PEOPLE NEWS".into())
        }
    }
}

/// What are we looking for?
#[derive(Debug, Clone, Copy)]
struct Search<'a> {
    limit: u32,
    after: Option<&'a str>,
}

/// One question after the other, and every answer is read to the end.
async fn ask(language: Language, port: u16, count: u32, search: Search<'_>) -> Outcome<()> {
    let counts = Counts::default();
    let mut line = Line::open(language, port, &counts).await?;
    let first = page(&mut line, search).await?; // the hellos do not count
    let (before, begin) = (counts.now(), Instant::now());
    for _ in 0..count {
        assert_eq!(page(&mut line, search).await?, first);
    }
    let (took, after) = (begin.elapsed(), counts.now());
    let each = |signs: u64| signs / u64::from(count);
    let micros = took.as_secs_f64() * 1e6 / f64::from(count);
    println!("{} {} {micros:.1}", each(after.0 - before.0), each(after.1 - before.1));
    Ok(())
}

/// Asks for one page, and counts the things on it.
async fn page(line: &mut Line, Search { limit, after }: Search<'_>) -> Outcome<usize> {
    if line.language == Language::Grpc {
        let mut house = LostThingsClient::with_origin(line, Uri::from_static(HOUSE));
        let (after, limit) = (after.map(ToOwned::to_owned), Some(limit.try_into()?));
        let ask = ListThingsRequest { limit, after, kind: None };
        let page = house.list_things(with_badge(ask)?).await?.into_inner();
        return Ok(page.things.len());
    }
    let after = after.map(|after| format!("&after={after}")).unwrap_or_default();
    let letter = letter(line.language, &format!("/v1/things?limit={limit}{after}"))?;
    let answer = line.send(letter).await?;
    let page = answer.into_body().collect().await?.to_bytes();
    let page: Value = serde_json::from_slice(&page)?;
    Ok(page["things"].as_array().map_or(0, Vec::len))
}

fn letter(language: Language, address: &str) -> Outcome<Request<Body>> {
    let letter = Request::builder().method(Method::GET).header("authorization", BADGE);
    let letter = if language == Language::Json1 {
        letter.uri(address).header("host", "rides.example")
    } else {
        letter.uri(format!("{HOUSE}{address}"))
    };
    Ok(letter.body(Body::empty())?)
}

const BADGE: &str = "Bearer hotel-harbour";

fn with_badge<T>(ask: T) -> Outcome<tonic::Request<T>> {
    let mut ask = tonic::Request::new(ask);
    ask.metadata_mut().insert("authorization", BADGE.parse()?);
    Ok(ask)
}

/// So many people listen. As soon as all of them have heard the old news, we say `ready`.
async fn listen(language: Language, port: u16, people: usize, news: usize) -> Outcome<()> {
    let counts = Counts::default();
    let (tell, mut heard) = mpsc::unbounded_channel::<()>();
    let mut listeners = JoinSet::new();
    let on_one_line = if language == Language::Json1 { 1 } else { 100 };
    let mut left = people;
    while left > 0 {
        let line = Line::open(language, port, &counts).await?;
        for _ in 0..left.min(on_one_line) {
            listeners.spawn(listener(line.clone(), tell.clone()));
        }
        left -= left.min(on_one_line);
    }
    drop(tell);
    let old = old_news(port).await?;
    for _ in 0..people * old {
        heard.recv().await.ok_or("somebody has gone home")?;
    }
    println!("ready");
    for _ in 0..news {
        let before = counts.now();
        for _ in 0..people {
            heard.recv().await.ok_or("somebody has gone home")?;
        }
        println!("{}", (counts.now().1 - before.1) / people as u64);
    }
    listeners.shutdown().await;
    Ok(())
}

async fn old_news(port: u16) -> Outcome<usize> {
    let mut line = Line::open(Language::Json2, port, &Counts::default()).await?;
    page(&mut line, Search { limit: 100, after: None }).await
}

/// He only says when he has heard something.
async fn listener(mut line: Line, tell: mpsc::UnboundedSender<()>) -> Outcome<()> {
    if line.language == Language::Grpc {
        let mut house = LostThingsClient::with_origin(&mut line, Uri::from_static(HOUSE));
        let ask = with_badge(WatchThingsRequest::default())?;
        let mut news = house.watch_things(ask).await?.into_inner();
        while let Some(news) = news.message().await? {
            news.thing.ok_or_else(|| io::Error::other("nothing"))?;
            tell.send(())?;
        }
        return Ok(());
    }
    let answer = line.send(letter(line.language, "/v1/news")?).await?;
    let mut signs = answer.into_body().into_data_stream();
    let mut rest = Vec::new();
    while let Some(more) = signs.next().await {
        rest.extend_from_slice(&more?);
        while let Some(end) = rest.windows(2).position(|two| two == b"\n\n") {
            let event: Vec<u8> = rest.drain(..end + 2).collect();
            let data = event.split(|&c| c == b'\n').find_map(|row| row.strip_prefix(b"data: "));
            if let Some(data) = data {
                let _: Value = serde_json::from_slice(data)?;
                tell.send(())?;
            }
        }
    }
    Ok(())
}

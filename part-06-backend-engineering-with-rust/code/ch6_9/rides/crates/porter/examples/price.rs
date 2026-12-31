//! Whose badge is this? Four places know the answer. What does one look cost, and how soon do they
//! notice that we have taken the badge back? It needs a database (`SHELF`) and a board (`BOARD`).

use jsonwebtoken::{Algorithm, DecodingKey, EncodingKey, Header, Validation, decode, encode};
use porter::{Phone, Porter, Post, Site};
use redis::AsyncCommands;
use serde::{Deserialize, Serialize};
use sqlx::{query, query_scalar};
use std::error::Error;
use std::hint::black_box;
use std::time::{Duration, Instant};
use webauthn_rs::prelude::Uuid;

const MANY: u32 = 2_000;

struct Nobody;

impl Post for Nobody {
    fn send(&self, _: &Phone, _: &str) {}
}

#[derive(Serialize, Deserialize)]
struct Says {
    sub: String,
    exp: u64,
}

/// The one in the middle, out of many looks.
fn middle(mut times: Vec<Duration>) -> f64 {
    times.sort_unstable();
    times[times.len() / 2].as_secs_f64() * 1e6
}

fn row(name: &str, micros: f64, gone: &str) {
    println!("{name:48}{micros:>9.1} µs    {gone}");
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let board = format!("redis+unix://{}", std::env::var("BOARD")?);
    let shelf = old::Shelf::open(&std::env::var("SHELF")?, 4).await?;
    shelf.renew().await?;
    let lines = shelf.lines();
    let site = Site::read("https://rides.example").ok_or("an address")?;
    let pepper = b"only for this measurement, and never for a house";
    let porter = Porter::at_work(lines.clone(), &board, site, pepper, Box::new(Nobody)).await?;

    // So many programs with a badge.
    let guest: i32 = query_scalar("SELECT min(guest) FROM guests").fetch_one(lines).await?;
    let new = "INSERT INTO programs (program, guest) VALUES ('many', $1) ON CONFLICT DO NOTHING";
    query(new).bind(guest).execute(lines).await?;
    let new = "INSERT INTO badges (seal, program, guest, proof, until, idle)
        SELECT sha256(convert_to('badge ' || n, 'UTF8')), 'many', $1, 'word',
               now() + interval '1 h', interval '1 h' FROM generate_series(1, $2) AS n";
    query(new).bind(guest).bind(MANY.cast_signed()).execute(lines).await?;

    let (mut first, mut second) = (Vec::new(), Vec::new());
    for times in [&mut first, &mut second] {
        for n in 1..=MANY {
            let badge = format!("badge {n}");
            let start = Instant::now();
            assert!(porter.who(&badge).await?.is_some());
            times.push(start.elapsed());
        }
    }

    let mut line = redis::Client::open(board)?.get_multiplexed_async_connection().await?;
    let () = line.set("price", "somebody").await?;
    let mut third = Vec::new();
    for _ in 0..MANY {
        let start = Instant::now();
        let who: String = line.get("price").await?;
        third.push(start.elapsed());
        black_box(who);
    }

    // A letter with a seal: nobody has to be asked, but somebody has to calculate.
    let secret = Uuid::new_v4().into_bytes();
    let says = Says { sub: "somebody".to_owned(), exp: 4_000_000_000 };
    let letter =
        encode(&Header::new(Algorithm::HS256), &says, &EncodingKey::from_secret(&secret)?)?;
    let (key, looks) = (DecodingKey::from_secret(&secret)?, Validation::new(Algorithm::HS256));
    let mut fourth = Vec::new();
    for _ in 0..MANY {
        let start = Instant::now();
        black_box(decode::<Says>(&letter, &key, &looks)?);
        fourth.push(start.elapsed());
    }
    // The example of RFC 7515, A.3. It has got too old in 2011, but this does not matter here.
    let letter = "eyJhbGciOiJFUzI1NiJ9.eyJpc3MiOiJqb2UiLA0KICJleHAiOjEzMDA4MTkzODAsDQogImh0dHA6Ly9leGFtcGxlLmNvbS9pc19yb290Ijp0cnVlfQ.DtEhU3ljbEg8L38VWAfUAqOyKAM6-Xx-F4GawxaepmXFCgfTjDxw5djxLa8ISlSApmWQxfKTUJqPP3-Kg6NU1Q";
    let key = DecodingKey::from_ec_components(
        "f83OJ3D2xF1Bg8vub9tLe1gHMzV76e8Tus9uPHvRVEU",
        "x_FEzRu9m36HLN_tue659LNpXW6pCyStikYjKIWI5a0",
    )?;
    let mut looks = Validation::new(Algorithm::ES256);
    looks.validate_exp = false;
    let mut fifth = Vec::new();
    for _ in 0..MANY {
        let start = Instant::now();
        black_box(decode::<serde_json::Value>(letter, &key, &looks)?);
        fifth.push(start.elapsed());
    }

    println!("{:48}{:>12}    if we take the badge back", "", "one look");
    row("a badge, and a note on our own desk", middle(second), "gone when the bell has rung");
    row("a badge, and a note on the board (Redis)", middle(third), "gone at once");
    row("a badge, and our table (PostgreSQL)", middle(first), "gone at once");
    row("a letter with a seal, and a shared secret", middle(fourth), "good until its end");
    row("a letter with a seal, and a pair of keys", middle(fifth), "good until its end");
    Ok(())
}

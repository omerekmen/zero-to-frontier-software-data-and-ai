//! Rocket: the path, the kinds and the checks all stand in the line above a handler.

use rocket::config::{Config, LogLevel};
use rocket::serde::json::Json;
use rocket::{Build, Rocket, get, launch, routes};

#[get("/")]
fn hello() -> &'static str {
    small::HELLO
}

#[get("/things/<number>")]
fn thing(number: u32) -> Json<small::Thing> {
    Json(small::thing(number))
}

#[get("/heavy")]
fn heavy() -> &'static str {
    small::count()
}

#[launch]
fn house() -> Rocket<Build> {
    let config =
        Config { port: small::port(), log_level: LogLevel::Off, ..Config::release_default() };
    rocket::custom(config).mount("/", routes![hello, thing, heavy])
}

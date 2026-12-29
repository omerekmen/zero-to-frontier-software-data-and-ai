//! actix-web: every core has a thread with a runtime of its own. A phone stays with its thread.

use actix_web::{App, HttpServer, Responder, get, web};
use std::io;

#[get("/")]
async fn hello() -> impl Responder {
    small::HELLO
}

#[get("/things/{number}")]
async fn thing(number: web::Path<u32>) -> impl Responder {
    web::Json(small::thing(*number))
}

#[get("/heavy")]
async fn heavy() -> impl Responder {
    small::count()
}

#[get("/aside")]
async fn aside() -> impl Responder {
    web::block(small::count).await.unwrap_or("fallen over")
}

#[actix_web::main]
async fn main() -> io::Result<()> {
    HttpServer::new(|| App::new().service((hello, thing, heavy, aside)))
        .workers(small::workers())
        .bind(("127.0.0.1", small::port()))?
        .run()
        .await
}

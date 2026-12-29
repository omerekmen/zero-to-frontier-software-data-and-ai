//! ntex: from the man who began actix, and built in the same way.

#![allow(missing_docs)] // its macros write structs without a description

use ntex::SharedCfg;
use ntex::web::{self, App, HttpServer, Responder, get};
use std::io;

/// The smallest answer.
#[get("/")]
async fn hello() -> impl Responder {
    small::HELLO
}

/// One thing.
#[get("/things/{number}")]
async fn thing(number: web::types::Path<u32>) -> impl Responder {
    web::types::Json(small::thing(*number))
}

/// Everybody else on this thread has to wait.
#[get("/heavy")]
async fn heavy() -> impl Responder {
    small::count()
}

#[ntex::main]
async fn main() -> io::Result<()> {
    HttpServer::new(async |_| App::new().service((hello, thing, heavy)))
        .bind(("127.0.0.1", small::port()), SharedCfg::new("small"))?
        .run()
        .await
}

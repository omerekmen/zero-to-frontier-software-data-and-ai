//! axum: one runtime for all cores. Whoever has time takes the next task.

use axum::extract::Path;
use axum::routing::get;
use axum::serve::ListenerExt;
use axum::{Json, Router};
use std::io;
use tokio::net::TcpListener;
use tokio::task::spawn_blocking;

#[tokio::main]
async fn main() -> io::Result<()> {
    let house = Router::new()
        .route("/", get(async || small::HELLO))
        .route("/things/{number}", get(async |Path(number): Path<u32>| Json(small::thing(number))))
        .route("/heavy", get(async || small::count()))
        .route("/aside", get(async || spawn_blocking(small::count).await.unwrap_or("fallen over")));
    let door = TcpListener::bind(("127.0.0.1", small::port())).await?;
    let door = door.tap_io(|phone| {
        let _ = phone.set_nodelay(true); // in version 0.8, this is not the default
    });
    axum::serve(door, house).await
}

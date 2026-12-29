//! poem: small, and with a sister that writes the description of an API.

use poem::listener::TcpListener;
use poem::web::{Json, Path};
use poem::{Route, Server, get, handler};
use std::io;

#[handler]
fn hello() -> &'static str {
    small::HELLO
}

#[handler]
fn thing(Path(number): Path<u32>) -> Json<small::Thing> {
    Json(small::thing(number))
}

#[handler]
fn heavy() -> &'static str {
    small::count()
}

#[tokio::main]
async fn main() -> io::Result<()> {
    let house =
        Route::new().at("/", get(hello)).at("/things/:number", get(thing)).at("/heavy", get(heavy));
    Server::new(TcpListener::bind(("127.0.0.1", small::port()))).run(house).await
}

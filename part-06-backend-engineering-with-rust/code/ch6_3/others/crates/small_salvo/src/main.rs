//! Salvo: a router is a tree, and everything in it is a handler.

use salvo::prelude::*;

#[handler]
async fn hello() -> &'static str {
    small::HELLO
}

#[handler]
async fn thing(letter: &mut Request) -> Result<Json<small::Thing>, StatusError> {
    letter.param("number").map(|number| Json(small::thing(number))).ok_or(StatusError::not_found())
}

#[handler]
async fn heavy() -> &'static str {
    small::count()
}

#[tokio::main]
async fn main() {
    let house = Router::new()
        .get(hello)
        .push(Router::with_path("things/{number}").get(thing))
        .push(Router::with_path("heavy").get(heavy));
    let door = TcpListener::new(("127.0.0.1", small::port())).bind().await;
    Server::new(door).serve(house).await;
}

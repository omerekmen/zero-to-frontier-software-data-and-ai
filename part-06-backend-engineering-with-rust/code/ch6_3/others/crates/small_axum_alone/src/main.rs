//! The same house with axum, but built as actix-web builds it: every core has a thread, a runtime
//! and a door of its own, and the system gives every new phone to one of the doors.

use axum::extract::Path;
use axum::routing::get;
use axum::serve::ListenerExt;
use axum::{Json, Router};
use socket2::{Domain, Socket, Type};
use std::net::{Ipv4Addr, SocketAddr};
use std::{io, thread};
use tokio::net::TcpListener;

fn main() -> io::Result<()> {
    let cores = thread::available_parallelism()?.get();
    thread::scope(|threads| {
        let doors: Vec<_> = (0..cores).map(|_| threads.spawn(one_core)).collect();
        doors.into_iter().try_for_each(|door| door.join().expect("nobody falls over"))
    })
}

#[tokio::main(flavor = "current_thread")]
async fn one_core() -> io::Result<()> {
    let house = Router::new()
        .route("/", get(async || small::HELLO))
        .route("/things/{number}", get(async |Path(number): Path<u32>| Json(small::thing(number))))
        .route("/heavy", get(async || small::count()));
    let door = Socket::new(Domain::IPV4, Type::STREAM, None)?;
    door.set_reuse_address(true)?;
    door.set_reuse_port(true)?;
    door.set_nonblocking(true)?;
    door.bind(&SocketAddr::from((Ipv4Addr::LOCALHOST, small::port())).into())?;
    door.listen(1_024)?;
    let door = TcpListener::from_std(door.into())?.tap_io(|phone| {
        let _ = phone.set_nodelay(true);
    });
    axum::serve(door, house).await
}

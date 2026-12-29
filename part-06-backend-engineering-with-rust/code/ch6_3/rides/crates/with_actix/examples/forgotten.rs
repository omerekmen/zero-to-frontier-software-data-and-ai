//! What becomes of a task that a handler has begun, when the house closes?
//!
//! Every worker of actix-web is a thread with a runtime of its own. When the worker goes home, its
//! runtime ends, and with it every task that somebody has begun there.

use actix_web::{App, HttpResponse, HttpServer, web};
use std::io;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpStream;
use tokio::runtime::Handle;
use tokio::time::sleep;

/// Says at once that we work on it, and begins with work that needs 300 milliseconds.
async fn begin(home: web::Data<Option<Handle>>, done: web::Data<Arc<AtomicBool>>) -> HttpResponse {
    let done = Arc::clone(&done);
    let work = async move {
        sleep(Duration::from_millis(300)).await;
        done.store(true, Ordering::SeqCst);
    };
    match home.as_ref() {
        Some(main) => main.spawn(work),
        None => tokio::spawn(work),
    };
    HttpResponse::Accepted().finish()
}

/// Opens a house, writes one letter, closes the house in peace, and waits a whole second more.
async fn evening(home: Option<Handle>) -> io::Result<bool> {
    let done = Arc::new(AtomicBool::new(false));
    let (home, seen) = (web::Data::new(home), web::Data::new(Arc::clone(&done)));
    let app = move || {
        App::new().app_data(home.clone()).app_data(seen.clone()).default_service(web::to(begin))
    };
    let server = HttpServer::new(app).workers(1).bind("127.0.0.1:0")?;
    let (address, server) = (server.addrs()[0], server.run());
    let (door, server) = (server.handle(), actix_web::rt::spawn(server));

    let mut phone = TcpStream::connect(address).await?;
    phone.write_all(b"GET / HTTP/1.1\r\nhost: rides\r\nconnection: close\r\n\r\n").await?;
    let mut answer = String::new();
    phone.read_to_string(&mut answer).await?;
    print!("{:<24}", answer.lines().next().unwrap_or_default());

    door.stop(true).await;
    let _ = server.await;
    sleep(Duration::from_secs(1)).await;
    Ok(done.load(Ordering::SeqCst))
}

#[actix_web::main]
async fn main() -> io::Result<()> {
    for (name, home) in [("on the worker", None), ("at home, in main", Some(Handle::current()))] {
        let done = evening(home).await?;
        println!("begun {name:<18}{}", if done { "it is done" } else { "it is lost" });
    }
    Ok(())
}

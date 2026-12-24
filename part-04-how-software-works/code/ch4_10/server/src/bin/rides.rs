//! Rides as a web server. Usage: rides threads|pool|loop|both ADDRESS [NUMBER OF THREADS]

use server::rides::Rides;
use server::talk::{Handler, Question};
use server::{blocking, evented};
use std::io;
use std::net::TcpListener;
use std::sync::Arc;
use threads::pool::Pool;

fn main() -> io::Result<()> {
    let words: Vec<String> = std::env::args().skip(1).collect();
    let [kind, address, rest @ ..] = &words[..] else {
        panic!("Usage: rides threads|pool|loop|both ADDRESS [NUMBER OF THREADS]")
    };
    let size = rest.first().map(|number| number.parse().expect("a number of threads"));
    let door = TcpListener::bind(address)?;
    let rides = Rides::default();
    let handler: Arc<Handler> = Arc::new(move |question: &Question| rides.answer(question));
    match kind.as_str() {
        "threads" => blocking::a_thread_for_each(&door, &handler),
        "pool" => blocking::a_pool(&door, &handler, &Pool::new(size.unwrap_or(100), 10_000)),
        "loop" => evented::all(door, handler, None),
        "both" => evented::all(door, handler, Some(Pool::new(size.unwrap_or(4), 1_000))),
        _ => panic!("we have no server of the kind {kind}"),
    }
}

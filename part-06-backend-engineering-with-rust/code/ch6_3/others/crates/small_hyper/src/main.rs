//! hyper alone: it reads and writes letters, and everything else is our own work.

use bytes::Bytes;
use http_body_util::Full;
use hyper::body::Incoming;
use hyper::header::{CONTENT_TYPE, HeaderValue};
use hyper::server::conn::http1;
use hyper::service::service_fn;
use hyper::{Request, Response, StatusCode};
use hyper_util::rt::TokioIo;
use std::convert::Infallible;
use std::io;
use tokio::net::TcpListener;

#[tokio::main]
async fn main() -> io::Result<()> {
    let door = TcpListener::bind(("127.0.0.1", small::port())).await?;
    loop {
        let (phone, _) = door.accept().await?;
        phone.set_nodelay(true)?;
        let line = http1::Builder::new().serve_connection(TokioIo::new(phone), service_fn(answer));
        tokio::spawn(line);
    }
}

async fn answer(letter: Request<Incoming>) -> Result<Response<Full<Bytes>>, Infallible> {
    let path: Vec<&str> = letter.uri().path().split('/').skip(1).collect();
    let (kind, body) = match path.as_slice() {
        [""] => ("text/plain", small::HELLO.into()),
        ["heavy"] => ("text/plain", small::count().into()),
        ["things", number] if let Ok(number) = number.parse() => {
            ("application/json", serde_json::to_vec(&small::thing(number)).unwrap_or_default())
        }
        _ => {
            let mut nothing = Response::default();
            *nothing.status_mut() = StatusCode::NOT_FOUND;
            return Ok(nothing);
        }
    };
    let mut answer = Response::new(Full::from(body));
    answer.headers_mut().insert(CONTENT_TYPE, HeaderValue::from_static(kind));
    Ok(answer)
}

//! One line. The first signs say which language it is.

use axum::Router;
use desk::{LETTER, Polite, SILENCE};
use http_body_util::BodyExt;
use hyper::service::{Service, service_fn};
use hyper_util::rt::{TokioExecutor, TokioIo, TokioTimer};
use hyper_util::server::conn::auto::Builder;
use hyper_util::service::TowerToHyperService;
use std::pin::pin;
use tokio::net::TcpStream;
use tokio::sync::watch;
use tokio::time::timeout;

/// On one line, somebody can ask so many questions at the same time.
const AT_ONCE: u32 = 100;

/// An old line begins with a word such as `GET`. A new one always begins with the same 24 signs,
/// which nobody could mistake for a letter. So one port is enough for both.
pub async fn one_line(house: Router, phone: TcpStream, mut closing: watch::Receiver<bool>) {
    let open = Open::default();
    let mut builder = Builder::new(TokioExecutor::new());
    builder.http1().timer(TokioTimer::new()).header_read_timeout(LETTER);
    let new = &mut builder.http2();
    new.timer(TokioTimer::new()).max_concurrent_streams(AT_ONCE);
    new.keep_alive_interval(SILENCE).keep_alive_timeout(LETTER); // are you still there?
    let (house, questions) = (TowerToHyperService::new(house), open.clone());
    let service = service_fn(move |letter| {
        let (answer, question) = (house.call(letter), questions.one_more());
        async move {
            let answer = answer.await?;
            // As long as somebody reads this answer, the question is open.
            Ok::<_, std::convert::Infallible>(answer.map(|body| {
                body.map_frame(move |frame| {
                    let _open = &question;
                    frame
                })
            }))
        }
    });
    let mut line = pin!(builder.serve_connection(TokioIo::new(Polite::new(phone)), service));
    tokio::select! {
        _ = &mut line => return,
        () = open.silence() => {}
        _ = closing.wait_for(|closing| *closing) => {}
    }
    line.as_mut().graceful_shutdown();
    let _ = line.await;
}

/// How many questions are open on this line?
#[derive(Debug, Clone, Default)]
struct Open(watch::Sender<u32>);

impl Open {
    fn one_more(&self) -> Question {
        self.0.send_modify(|open| *open += 1);
        Question(self.clone())
    }

    /// Waits until nobody has asked anything for a while. A new line can be silent for ever, and
    /// hyper does not mind. But it would keep its seat.
    async fn silence(&self) {
        let mut open = self.0.subscribe();
        loop {
            let asked = open.wait_for(|open| *open == 0).await.is_ok();
            if !asked || timeout(SILENCE, open.changed()).await.is_err() {
                return;
            }
        }
    }
}

/// An open question.
#[derive(Debug)]
struct Question(Open);

impl Drop for Question {
    fn drop(&mut self) {
        self.0.0.send_modify(|open| *open -= 1);
    }
}

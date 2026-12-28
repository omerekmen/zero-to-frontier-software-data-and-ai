//! The server: it answers phones, and somebody is waiting for every answer.

use crate::office::{No, Office};
use door::{Answer, Letter, Unreadable, quoted};
use std::io::{BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::atomic::{AtomicU64, Ordering};
use std::thread;
use std::time::Duration;
use watch::Watch;
use words::Thing;

/// Whoever says nothing for so long is not waited for any more.
const PATIENCE: Duration = Duration::from_secs(5);

/// Answers phones for ever, each one with a thread of its own.
pub fn serve(office: &Office, door: &TcpListener) {
    let count = AtomicU64::new(1);
    thread::scope(|s| {
        for phone in door.incoming().flatten() {
            let number = count.fetch_add(1, Ordering::Relaxed);
            s.spawn(move || {
                let watch = Watch::start();
                let about = answer(office, &phone, &watch);
                let line = format!("request={number} {about}{}\n", watch.line());
                let _ = std::io::stdout().write_all(line.as_bytes());
            });
        }
    });
}

/// One phone, one letter, one answer. What comes back is for our own log.
fn answer(office: &Office, phone: &TcpStream, watch: &Watch) -> String {
    let _ = phone.set_read_timeout(Some(PATIENCE));
    let _ = phone.set_nodelay(true);
    let letter = match watch.station("read", || door::read(BufReader::new(phone))) {
        Ok(letter) => letter,
        Err(Unreadable::Strange) => {
            let _ = sorry(400, "I cannot read this").send(phone);
            return "unreadable status=400".into();
        }
        Err(_) => return "unreadable status=none".into(),
    };
    let answer = route(office, &letter, watch);
    let _ = watch.station("answer", || answer.send(phone));
    // `{:?}`, because the path comes from outside, and nobody may write lines of his own into our log
    format!(
        "{:?} {:?} status={}",
        letter.method, letter.path, answer.status
    )
}

/// Which wish belongs to which letter?
fn route(office: &Office, letter: &Letter, watch: &Watch) -> Answer {
    let path: Vec<&str> = letter.path.trim_start_matches('/').split('/').collect();
    let result = match (letter.method.as_str(), path.as_slice()) {
        ("GET", ["health"]) => return fine(200, r#"{"ok":true}"#.into()),
        ("GET", ["things"]) => mine(office, letter),
        ("POST", ["things", thing, "bring"]) => bring(office, letter, thing, watch),
        _ => Err(No::Nothing),
    };
    result.unwrap_or_else(|no| match no {
        No::Stranger => sorry(401, "who are you?"),
        No::Nothing => sorry(404, "nothing here"),
        No::NotStored => sorry(500, "please try again later"),
    })
}

fn mine(office: &Office, letter: &Letter) -> Result<Answer, No> {
    let things = office.mine(&letter.badge)?;
    let one = |(Thing(n), what, cents): &(Thing, String, words::Cents)| {
        let (what, home) = (quoted(what), quoted(&cents.to_string()));
        format!(r#"{{"thing":{n},"what":{what},"home":{home}}}"#)
    };
    let list: Vec<String> = things.iter().map(one).collect();
    Ok(fine(200, format!("[{}]", list.join(","))))
}

fn bring(office: &Office, letter: &Letter, thing: &str, watch: &Watch) -> Result<Answer, No> {
    let thing = Thing(thing.parse().map_err(|_| No::Nothing)?);
    let done = office.bring(&letter.badge, thing, watch)?;
    let (what, home) = (quoted(&done.what), quoted(&done.cents.to_string()));
    let body = format!(r#"{{"on its way":{what},"home":{home}}}"#);
    Ok(fine(if done.first { 201 } else { 200 }, body))
}

fn fine(status: u16, body: String) -> Answer {
    Answer { status, body }
}

fn sorry(status: u16, why: &str) -> Answer {
    let body = format!(r#"{{"error":{}}}"#, quoted(why));
    Answer { status, body }
}

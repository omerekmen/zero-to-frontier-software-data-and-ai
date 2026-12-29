//! The server: a task for every phone, and an end for every waiting.

use crate::office::{No, Office, OnItsWay};
use door::{Letter, Unreadable, quoted};
use std::io;
use std::pin::pin;
use std::sync::Arc;
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpSocket, TcpStream};
use tokio::sync::{OwnedSemaphorePermit, Semaphore};
use tokio::time::{sleep, timeout};
use words::{Cents, Thing};

/// So many phones are inside at the same time. The others wait in front of the door.
const SEATS: u32 = 15_000;
/// So much room is there in front of the door. Whoever finds none is not told so: his call gets
/// lost, and his phone tries it again after a whole second.
const QUEUE: u32 = 4_096;
/// No letter may be longer than this.
const LONGEST: usize = 8_192;
/// The whole letter has to be here in this time, and not only the next sign of it.
const LETTER: Duration = Duration::from_secs(10);
/// So long, somebody waits for an answer. Then he hears that we are still working on it.
const BUDGET: Duration = Duration::from_millis(500);
/// So long, the house stays open for those who are inside, when somebody has told us to stop.
const GOODBYE: Duration = Duration::from_secs(5);

/// Opens the door, only for this computer. `TcpListener::bind` would leave room for 128 calls.
///
/// # Errors
/// If somebody else has this port already.
pub fn open(port: u16) -> io::Result<TcpListener> {
    let door = TcpSocket::new_v4()?;
    door.set_reuseaddr(true)?; // so that a new server can begin where the old one has stopped
    door.bind(([127, 0, 0, 1], port).into())?;
    door.listen(QUEUE)
}

/// Answers phones until `stop` is ready. Then nobody comes in any more, whoever is inside gets
/// his answer, and every wish that has begun is finished.
pub async fn serve(office: Arc<Office>, door: TcpListener, stop: impl Future<Output = ()>) {
    let seats = Arc::new(Semaphore::new(SEATS as usize));
    let mut stop = pin!(stop);
    loop {
        let next = async {
            let seat = Arc::clone(&seats).acquire_owned().await;
            (seat, door.accept().await)
        };
        let (seat, phone) = tokio::select! {
            () = &mut stop => break,
            next = next => next,
        };
        match (seat, phone) {
            (Ok(seat), Ok((phone, _))) => {
                tokio::spawn(one_phone(Arc::clone(&office), phone, seat));
            }
            _ => sleep(Duration::from_millis(100)).await, // too many open lines. Not for ever
        }
    }
    drop(door);
    let quiet = async {
        let _ = seats.acquire_many(SEATS).await; // if we hold all seats, nobody sits any more
        office.quiet().await;
    };
    let _ = timeout(GOODBYE, quiet).await;
}

/// One phone, one letter, one answer. The seat is free again when this task ends, whatever happens.
async fn one_phone(office: Arc<Office>, mut phone: TcpStream, _seat: OwnedSemaphorePermit) {
    let (status, body) = match timeout(LETTER, whole_letter(&mut phone)).await {
        Ok(Ok(letter)) => tokio::select! {
            answer = route(&office, &letter) => answer,
            () = hangs_up(&mut phone) => return, // nobody waits for this answer any more
        },
        Ok(Err(Unreadable::Strange)) => sorry(400, "I cannot read this"),
        _ => return, // he is too slow, or he has gone
    };
    let answer = envelope(status, &body);
    let _ = timeout(LETTER, phone.write_all(answer.as_bytes())).await;
}

/// Waits until the line is dead. Whatever else she says in the meantime, we do not listen.
async fn hangs_up(phone: &mut TcpStream) {
    while matches!(phone.read(&mut [0; 64]).await, Ok(1..)) {}
}

/// Collects the signs of one letter. Only the waiting is new: the reader from chapter 6.1 takes
/// a letter that lies on the table as gladly as one that comes over a line.
async fn whole_letter(phone: &mut TcpStream) -> Result<Letter, Unreadable> {
    let mut signs = Vec::new();
    while !signs.windows(4).any(|four| four == b"\r\n\r\n") {
        if signs.len() > LONGEST || phone.read_buf(&mut signs).await? == 0 {
            return Err(Unreadable::NoEnd);
        }
    }
    door::read(signs.as_slice())
}

/// Which wish belongs to which letter?
async fn route(office: &Arc<Office>, letter: &Letter) -> (u16, String) {
    let path: Vec<&str> = letter.path.trim_start_matches('/').split('/').collect();
    let result = match (letter.method.as_str(), path.as_slice()) {
        ("GET", ["health"]) => return (200, r#"{"ok":true}"#.into()),
        ("GET", ["things"]) => mine(office, letter),
        ("POST", ["things", thing, "bring"]) => bring(office, letter, thing).await,
        _ => Err(No::Nothing),
    };
    result.unwrap_or_else(|no| match no {
        No::Stranger => sorry(401, "who are you?"),
        No::Nothing => sorry(404, "nothing here"),
        No::Courier => sorry(409, "no courier is free"),
        No::NotStored => sorry(500, "please try again later"),
        No::Full => sorry(503, "too many people are here, please come back in a minute"),
    })
}

fn mine(office: &Office, letter: &Letter) -> Result<(u16, String), No> {
    let things = office.mine(&letter.badge)?;
    let one = |(Thing(n), what, cents): &(Thing, String, Cents)| {
        let (what, home) = (quoted(what), quoted(&cents.to_string()));
        format!(r#"{{"thing":{n},"what":{what},"home":{home}}}"#)
    };
    let list: Vec<String> = things.iter().map(one).collect();
    Ok((200, format!("[{}]", list.join(","))))
}

async fn bring(office: &Arc<Office>, letter: &Letter, thing: &str) -> Result<(u16, String), No> {
    let thing = Thing(thing.parse().map_err(|_| No::Nothing)?);
    let mut wish = office.bring(&letter.badge, thing)?;
    let Ok(result) = timeout(BUDGET, wish.result()).await else {
        return Ok((202, r#"{"we are":"still working on it"}"#.into())); // and the work goes on
    };
    let OnItsWay { what, cents, .. } = result?;
    let (what, home) = (quoted(&what), quoted(&cents.to_string()));
    let body = format!(r#"{{"on its way":{what},"home":{home}}}"#);
    Ok((if wish.first { 201 } else { 200 }, body))
}

fn sorry(status: u16, why: &str) -> (u16, String) {
    (status, format!(r#"{{"error":{}}}"#, quoted(why)))
}

/// Writes the answer as HTTP wants it. Chapter 6.3 does this properly.
fn envelope(status: u16, body: &str) -> String {
    let reason = match status {
        200 => "OK",
        201 => "Created",
        202 => "Accepted",
        400 => "Bad Request",
        401 => "Unauthorized",
        404 => "Not Found",
        409 => "Conflict",
        503 => "Service Unavailable",
        _ => "Internal Server Error",
    };
    let length = body.len();
    format!(
        "HTTP/1.1 {status} {reason}\r\ncontent-type: application/json\r\n\
         content-length: {length}\r\nconnection: close\r\n\r\n{body}"
    )
}

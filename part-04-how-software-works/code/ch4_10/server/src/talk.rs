//! One conversation with a visitor. It knows nothing about sockets and clocks.

use letters::answer::{Answer, CONTENT_TYPE, Name, Value};
use letters::request::{Ending, Head};
use std::panic::{AssertUnwindSafe, catch_unwind};

pub const LONGEST_HEAD: usize = 16_384; // bytes
pub const LONGEST_BODY: usize = 1_000_000;
const CONNECTION: Name = Name::new("Connection");

/// A complete question. It borrows everything from the bytes that have arrived.
pub struct Question<'a> {
    pub head: &'a Head<'a>,
    pub body: &'a [u8],
}

#[derive(Clone, Debug, PartialEq)]
pub struct Reply {
    pub status: u16,
    pub kind: &'static str,
    pub body: Vec<u8>,
}

/// The application. Many threads may ask it at the same time.
pub type Handler = dyn Fn(&Question) -> Reply + Send + Sync;

/// What is to be done next?
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Step {
    /// Wait for more bytes. The question is not complete.
    Listen,
    /// Send the answer, and then ask again. The next question may be here already.
    Send,
    /// Send the answer, and hang up.
    Leave,
}

#[derive(Default)]
pub struct Talk {
    data: Vec<u8>, // has arrived, and nobody has answered it
}

impl Talk {
    pub fn hear(&mut self, bytes: &[u8]) {
        self.data.extend(bytes);
    }

    /// Looks for the next question, and for the place where it ends. The result is
    /// `Ok(None)` if it is not complete. An error is the status of our refusal.
    pub fn find(&self) -> Result<Option<(Head<'_>, usize)>, u16> {
        let head = match Head::read(&self.data) {
            Ok(Some(head)) => head,
            Ok(None) if self.data.len() <= LONGEST_HEAD => return Ok(None),
            Ok(None) => return Err(431),
            Err(_) => return Err(400),
        };
        let length = match head.ending {
            Ending::Length(length) if length <= LONGEST_BODY => length,
            Ending::Length(_) => return Err(413),
            Ending::Chunks => return Err(411),
        };
        let end = head.size + length;
        Ok((self.data.len() >= end).then_some((head, end)))
    }

    /// Answers the next question, if all of it is here. The answer is put behind `out`.
    pub fn next(&mut self, handler: &Handler, out: &mut Vec<u8>) -> Step {
        let (head, end) = match self.find() {
            Ok(Some(found)) => found,
            Ok(None) => return Step::Listen,
            Err(status) => return refuse(status, out),
        };
        let question = Question { head: &head, body: &self.data[head.size..end] };
        let reply = catch_unwind(AssertUnwindSafe(|| handler(&question)))
            .unwrap_or_else(|_| Reply::text(500, "This is our mistake, and not yours\n"));
        let last = head.header("Connection").is_some_and(|word| word.eq_ignore_ascii_case("close"));
        reply.write(head.method, last, out);
        self.data.drain(..end);
        if last { Step::Leave } else { Step::Send }
    }
}

/// Where would the next question begin? Nobody knows, so this answer is the last one.
fn refuse(status: u16, out: &mut Vec<u8>) -> Step {
    Reply::text(status, "We do not understand this letter\n").write("GET", true, out);
    Step::Leave
}

impl Reply {
    pub fn new(status: u16, kind: &'static str, body: impl Into<Vec<u8>>) -> Self {
        Self { status, kind, body: body.into() }
    }

    pub fn text(status: u16, body: impl Into<Vec<u8>>) -> Self {
        Self::new(status, "text/plain; charset=utf-8", body)
    }

    pub fn write(&self, method: &str, last: bool, out: &mut Vec<u8>) {
        let value = |text| Value::new(text).expect("our own words contain no end of a line");
        let mut answer = Answer::new(&mut *out, self.status, reason(self.status))
            .header(CONTENT_TYPE, &value(self.kind));
        if last {
            answer = answer.header(CONNECTION, &value("close"));
        }
        answer.body(&self.body).expect("a vector always has room");
        if method == "HEAD" {
            out.truncate(out.len() - self.body.len()); // only the headers
        }
    }
}

pub fn reason(status: u16) -> &'static str {
    match status {
        200 => "OK",
        201 => "Created",
        400 => "Bad Request",
        404 => "Not Found",
        405 => "Method Not Allowed",
        411 => "Length Required",
        413 => "Content Too Large",
        422 => "Unprocessable Content",
        431 => "Request Header Fields Too Large",
        500 => "Internal Server Error",
        503 => "Service Unavailable",
        _ => "Unknown",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const POST: &[u8] =
        b"POST /rides HTTP/1.1\r\nHost: rides.example\r\nContent-Length: 11\r\n\r\ncity=Lisbon";
    const GET: &[u8] = b"GET / HTTP/1.1\r\nHost: rides.example\r\n\r\n";

    /// Repeats what it has heard.
    fn parrot(question: &Question) -> Reply {
        if question.head.target == "/mistake" {
            panic!("our program has a mistake");
        }
        let text = [question.head.method.as_bytes(), b" ", question.body].concat();
        Reply::text(200, text)
    }

    fn bodies(out: &[u8]) -> Vec<&str> {
        let text = str::from_utf8(out).unwrap();
        text.split("HTTP/1.1 ").skip(1).map(|one| one.split_once("\r\n\r\n").unwrap().1).collect()
    }

    #[test]
    fn it_does_not_matter_how_the_bytes_arrive() {
        let letters = [GET, POST, GET].concat();
        for size in 1..=letters.len() {
            let (mut talk, mut out) = (Talk::default(), Vec::new());
            for part in letters.chunks(size) {
                talk.hear(part);
                while talk.next(&parrot, &mut out) == Step::Send {}
            }
            assert_eq!(bodies(&out), ["GET ", "POST city=Lisbon", "GET "], "in parts of {size}");
        }
    }

    #[test]
    fn a_mistake_in_our_program_costs_one_answer() {
        let (mut talk, mut out) = (Talk::default(), Vec::new());
        talk.hear(b"GET /mistake HTTP/1.1\r\nHost: rides.example\r\n\r\n");
        talk.hear(GET);
        assert_eq!(talk.next(&parrot, &mut out), Step::Send);
        assert_eq!(talk.next(&parrot, &mut out), Step::Send);
        assert_eq!(bodies(&out), ["This is our mistake, and not yours\n", "GET "]);
    }

    #[test]
    fn whoever_asks_too_much_is_sent_away() {
        for (letter, status) in [
            ("POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 1000001\r\n\r\n".into(), 413),
            ("POST / HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n".into(), 411),
            ("GET / HTTP/1.1\r\nHost: a\r\nHost: b\r\n\r\n".into(), 400),
            (format!("GET / HTTP/1.1\r\nName: {}", "a".repeat(LONGEST_HEAD)), 431),
        ] {
            let (mut talk, mut out) = (Talk::default(), Vec::new());
            talk.hear(letter.as_bytes());
            assert_eq!(talk.next(&parrot, &mut out), Step::Leave);
            assert!(out.starts_with(format!("HTTP/1.1 {status} ").as_bytes()), "{status}");
        }
    }

    #[test]
    fn whoever_wants_only_the_headers_gets_no_body() {
        let (mut talk, mut out) = (Talk::default(), Vec::new());
        talk.hear(b"HEAD / HTTP/1.1\r\nHost: a\r\nConnection: close\r\n\r\n");
        assert_eq!(talk.next(&parrot, &mut out), Step::Leave);
        assert!(out.ends_with(b"Connection: close\r\nContent-Length: 5\r\n\r\n"));
    }
}

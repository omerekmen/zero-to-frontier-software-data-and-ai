//! An answer in its right order: first the status, then the headers, and then the body.

use std::io::{self, Write};
use std::marker::PhantomData;

/// The two stages of an answer. They are only names: no value of them ever exists.
pub enum Head {}
pub enum Body {}

/// The name of a header. A wrong one does not even compile, if it stands in a `const`.
#[derive(Clone, Copy)]
pub struct Name(&'static str);

pub const CONTENT_TYPE: Name = Name::new("Content-Type");
pub const SET_COOKIE: Name = Name::new("Set-Cookie");

impl Name {
    pub const fn new(name: &'static str) -> Self {
        let bytes = name.as_bytes();
        let mut place = 0;
        while place < bytes.len() {
            assert!(bytes[place].is_ascii_alphanumeric() || bytes[place] == b'-');
            place += 1;
        }
        assert!(place > 0);
        Self(name)
    }
}

/// The value of a header. Whoever holds one knows: there is no end of a line in it.
#[derive(Clone, Debug, PartialEq)]
pub struct Value(String);

impl Value {
    pub fn new(text: impl Into<String>) -> Option<Self> {
        let text = text.into();
        text.bytes().all(|byte| matches!(byte, b'\t' | b' '..=b'~')).then_some(Self(text))
    }
}

#[must_use = "without an end, the visitor waits for ever"]
pub struct Answer<W: Write, Stage> {
    out: W,
    head: Vec<u8>,
    stage: PhantomData<Stage>,
}

impl<W: Write> Answer<W, Head> {
    pub fn new(out: W, status: u16, reason: &'static str) -> Self {
        let head = format!("HTTP/1.1 {status} {reason}\r\n").into_bytes();
        Self { out, head, stage: PhantomData }
    }

    pub fn header(mut self, name: Name, value: &Value) -> Self {
        self.line(name.0, &value.0);
        self
    }

    /// The whole body at once. Afterwards, there is no answer any more.
    pub fn body(mut self, body: &[u8]) -> io::Result<()> {
        self.line("Content-Length", &body.len().to_string());
        self.head.extend(b"\r\n");
        self.head.extend(body);
        self.out.write_all(&self.head)
    }

    /// The body will come in pieces. From now on, headers are no longer possible.
    pub fn stream(mut self) -> io::Result<Answer<W, Body>> {
        self.line("Transfer-Encoding", "chunked");
        self.head.extend(b"\r\n");
        self.out.write_all(&self.head)?;
        Ok(Answer { out: self.out, head: Vec::new(), stage: PhantomData })
    }

    fn line(&mut self, name: &str, value: &str) {
        for part in [name, ": ", value, "\r\n"] {
            self.head.extend(part.as_bytes());
        }
    }
}

impl<W: Write> Answer<W, Body> {
    pub fn send(&mut self, piece: &[u8]) -> io::Result<()> {
        if piece.is_empty() {
            return Ok(()); // an empty chunk would be the end
        }
        write!(self.out, "{:x}\r\n", piece.len())?;
        self.out.write_all(piece)?;
        self.out.write_all(b"\r\n")
    }

    pub fn end(mut self) -> io::Result<()> {
        self.out.write_all(b"0\r\n\r\n")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_answer_in_one_piece_and_one_in_many() {
        let mut out = Vec::new();
        let kind = Value::new("text/plain").unwrap();
        Answer::new(&mut out, 200, "OK").header(CONTENT_TYPE, &kind).body(b"7.05").unwrap();
        assert_eq!(
            out,
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 4\r\n\r\n7.05"
        );
        out.clear();
        let mut answer = Answer::new(&mut out, 200, "OK").stream().unwrap();
        for piece in ["Ben comes ", "", "in 4 minutes."] {
            answer.send(piece.as_bytes()).unwrap();
        }
        answer.end().unwrap();
        assert!(out.ends_with(b"\r\n\r\na\r\nBen comes \r\nd\r\nin 4 minutes.\r\n0\r\n\r\n"));
    }

    #[test]
    fn a_name_cannot_smuggle_a_header() {
        assert_eq!(Value::new("name=Ana\r\nSet-Cookie: admin=1"), None);
        assert!(Value::new("name=Ana; Secure").is_some());
    }

    #[test]
    fn the_stages_cost_nothing() {
        let whole = size_of::<Answer<&mut Vec<u8>, Head>>();
        assert_eq!(whole, size_of::<&mut Vec<u8>>() + size_of::<Vec<u8>>());
    }
}

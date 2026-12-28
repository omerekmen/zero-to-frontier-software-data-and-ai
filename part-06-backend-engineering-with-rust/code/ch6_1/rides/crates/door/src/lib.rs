//! Letters that come in, and answers that go out: a very small piece of HTTP.
//!
//! It is enough for `curl`, and for this chapter. Chapter 6.3 writes the real one.

use std::io::{self, BufRead, Write};

/// No letter may have a longer head than this.
const LONGEST: u64 = 8_192;

/// What a phone has written to us.
#[derive(Debug, PartialEq, Eq)]
pub struct Letter {
    /// `GET`, `POST`, and so on.
    pub method: String,
    /// What is it about?
    pub path: String,
    /// The badge that the phone shows us. Everybody can write anything here.
    pub badge: String,
}

/// Why we could not read a letter.
#[derive(Debug)]
pub enum Unreadable {
    /// It never ends, or somebody has stopped in the middle.
    NoEnd,
    /// This is not HTTP, or not the part of it that we know.
    Strange,
    /// The line is dead.
    Line(io::Error),
}

impl From<io::Error> for Unreadable {
    fn from(error: io::Error) -> Self {
        Self::Line(error)
    }
}

/// Reads one letter, up to the empty line. Our letters have no body.
///
/// # Errors
/// See [`Unreadable`].
pub fn read(from: impl BufRead) -> Result<Letter, Unreadable> {
    let mut from = from.take(LONGEST);
    let mut line = String::new();
    let mut next = |line: &mut String| {
        line.clear();
        from.read_line(line)?;
        if line.ends_with('\n') {
            Ok(())
        } else {
            Err(Unreadable::NoEnd)
        }
    };
    next(&mut line)?;
    let mut words = line.split_whitespace();
    let (Some(method), Some(path), Some("HTTP/1.1"), None) =
        (words.next(), words.next(), words.next(), words.next())
    else {
        return Err(Unreadable::Strange);
    };
    let (method, path) = (method.to_owned(), path.to_owned());
    let mut badge = String::new();
    loop {
        next(&mut line)?;
        let head = line.trim_end();
        if head.is_empty() {
            return Ok(Letter {
                method,
                path,
                badge,
            });
        }
        let (name, value) = head.split_once(':').ok_or(Unreadable::Strange)?;
        match name.to_ascii_lowercase().as_str() {
            "authorization" => {
                badge = value
                    .trim()
                    .strip_prefix("Bearer ")
                    .unwrap_or_default()
                    .into();
            }
            "content-length" if value.trim() != "0" => return Err(Unreadable::Strange),
            "transfer-encoding" => return Err(Unreadable::Strange),
            _ => {}
        }
    }
}

/// What we write back.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Answer {
    /// 200 is fine, 4xx is a mistake of the phone, and 5xx is a mistake of ours.
    pub status: u16,
    /// JSON.
    pub body: String,
}

impl Answer {
    /// Sends the answer in one piece.
    ///
    /// # Errors
    /// If the phone has gone away in the meantime.
    pub fn send(&self, mut to: impl Write) -> io::Result<()> {
        let reason = match self.status {
            200 => "OK",
            201 => "Created",
            400 => "Bad Request",
            401 => "Unauthorized",
            404 => "Not Found",
            _ => "Internal Server Error",
        };
        let (status, body, length) = (self.status, &self.body, self.body.len());
        let answer = format!(
            "HTTP/1.1 {status} {reason}\r\ncontent-type: application/json\r\n\
             content-length: {length}\r\nconnection: close\r\n\r\n{body}"
        );
        to.write_all(answer.as_bytes())
    }
}

/// A text as JSON wants it, with its quotes. The text comes from outside, so it can hold anything.
#[must_use]
pub fn quoted(text: &str) -> String {
    let mut json = String::from('"');
    for sign in text.chars() {
        match sign {
            '"' => json.push_str("\\\""),
            '\\' => json.push_str("\\\\"),
            sign if sign < ' ' => json.push_str(&format!("\\u{:04x}", u32::from(sign))),
            sign => json.push(sign),
        }
    }
    json.push('"');
    json
}

#[cfg(test)]
mod tests {
    use super::{Answer, LONGEST, Letter, Unreadable, quoted, read};

    #[test]
    fn a_letter_from_curl() {
        let text = "POST /things/3/bring HTTP/1.1\r\nHost: localhost\r\n\
                    Authorization: Bearer ana-17\r\n\r\n";
        let letter = read(text.as_bytes()).unwrap();
        let (method, path) = ("POST".into(), "/things/3/bring".into());
        let badge = "ana-17".into();
        assert_eq!(
            letter,
            Letter {
                method,
                path,
                badge
            }
        );
    }

    #[test]
    fn letters_that_we_do_not_read() {
        let endless = format!("GET / HTTP/1.1\r\nx: {}", "a".repeat(LONGEST as usize));
        let no_end = ["", "GET / HTTP/1.1\r\nhost: x", &endless];
        for text in no_end {
            assert!(matches!(read(text.as_bytes()), Err(Unreadable::NoEnd)));
        }
        let strange = [
            "HELLO\r\n\r\n",
            "GET / HTTP/1.1 please\r\n\r\n",
            "GET / HTTP/1.1\r\nno colon\r\n\r\n",
            "GET / HTTP/1.1\r\ncontent-length: 5\r\n\r\nhello",
            "GET / HTTP/1.1\r\ntransfer-encoding: chunked\r\n\r\n",
        ];
        for text in strange {
            assert!(matches!(read(text.as_bytes()), Err(Unreadable::Strange)));
        }
    }

    #[test]
    fn an_answer_says_how_long_it_is() {
        let mut out = Vec::new();
        let body = r#"{"what":"ç"}"#.to_owned();
        Answer { status: 200, body }.send(&mut out).unwrap();
        let text = String::from_utf8(out).unwrap();
        assert!(text.starts_with("HTTP/1.1 200 OK\r\n"));
        assert!(text.contains("content-length: 13\r\n"));
    }

    #[test]
    fn a_text_from_outside_stays_a_text() {
        assert_eq!(quoted("a \"red\" bag"), r#""a \"red\" bag""#);
        assert_eq!(quoted("a\\b\n"), r#""a\\b\u000a""#);
    }
}

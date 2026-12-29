//! One phone: a line, the letters that wait for an answer, and what has arrived.

use mio::net::TcpStream;
use std::collections::VecDeque;
use std::io::{self, ErrorKind, Read, Write};
use std::time::Instant;

/// A line to the server.
#[derive(Debug)]
pub struct Phone {
    /// The line itself.
    pub line: TcpStream,
    /// For every letter without an answer: since when does somebody wait?
    pub since: VecDeque<Instant>,
    /// Letters that nobody has written yet, because he still waits for the last answer. When did
    /// he want to write them?
    pub planned: VecDeque<Instant>,
    unsent: Vec<u8>,
    table: Vec<u8>,
}

/// One answer: its number, and how many signs it has.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Answer {
    /// Such as 200.
    pub status: u16,
    /// The head and the body together.
    pub length: usize,
}

impl Phone {
    /// A new line, on which nothing has happened yet.
    #[must_use]
    pub fn new(line: TcpStream) -> Self {
        Self {
            line,
            since: VecDeque::new(),
            planned: VecDeque::new(),
            unsent: vec![],
            table: vec![],
        }
    }

    /// Writes a letter for somebody who has waited since then. What does not fit, waits here.
    ///
    /// # Errors
    /// If the line is dead.
    pub fn write(&mut self, letter: &[u8], since: Instant) -> io::Result<()> {
        self.since.push_back(since);
        self.unsent.extend_from_slice(letter);
        self.push()
    }

    /// Writes the next planned letter, if there is one, and if nobody waits here.
    ///
    /// # Errors
    /// If the line is dead.
    pub fn write_next(&mut self, letter: &mut impl FnMut() -> String) -> io::Result<()> {
        match self.planned.pop_front_if(|_| self.since.is_empty()) {
            Some(due) => self.write(letter().as_bytes(), due),
            None => Ok(()),
        }
    }

    /// Sends as much as the line takes.
    ///
    /// # Errors
    /// If the line is dead.
    pub fn push(&mut self) -> io::Result<()> {
        while !self.unsent.is_empty() {
            match self.line.write(&self.unsent) {
                Ok(0) => return Err(ErrorKind::WriteZero.into()),
                Ok(sent) => drop(self.unsent.drain(..sent)),
                Err(why) if why.kind() == ErrorKind::WouldBlock => return Ok(()),
                Err(why) => return Err(why),
            }
        }
        Ok(())
    }

    /// Reads everything that has arrived.
    ///
    /// # Errors
    /// If the other side has hung up.
    pub fn listen(&mut self, signs: &mut [u8]) -> io::Result<()> {
        loop {
            match self.line.read(signs) {
                Ok(0) => return Err(ErrorKind::UnexpectedEof.into()),
                Ok(count) => {
                    self.table.extend_from_slice(&signs[..count]);
                    if count < signs.len() {
                        return Ok(()); // this was all
                    }
                }
                Err(why) if why.kind() == ErrorKind::WouldBlock => return Ok(()),
                Err(why) => return Err(why),
            }
        }
    }

    /// Takes the next answer from the table, if all of it is there.
    pub fn answer(&mut self) -> Option<(u16, Instant)> {
        let answer = answer(&self.table)?;
        self.table.drain(..answer.length);
        Some((answer.status, self.since.pop_front()?))
    }
}

/// Is there a whole answer at the beginning? We trust our own servers, so this is no strict reader.
#[must_use]
pub fn answer(table: &[u8]) -> Option<Answer> {
    let end = table.windows(4).position(|signs| signs == b"\r\n\r\n")? + 4;
    let head = std::str::from_utf8(&table[..end]).ok()?;
    let status = head.get(9..12)?.parse().ok()?;
    let field = |wanted: &str| {
        let mut rows = head.split("\r\n").skip(1).filter_map(|row| row.split_once(':'));
        rows.find(|(name, _)| name.eq_ignore_ascii_case(wanted)).map(|(_, value)| value.trim())
    };
    let length = match field("content-length") {
        Some(count) => end + count.parse::<usize>().ok()?,
        None if field("transfer-encoding") == Some("chunked") => {
            let mut next = end;
            loop {
                let line = table[next..].windows(2).position(|signs| signs == b"\r\n")?;
                let size = std::str::from_utf8(&table[next..next + line]).ok()?;
                let size = usize::from_str_radix(size, 16).ok()?;
                next += line + 2 + size + 2;
                if size == 0 {
                    break next;
                }
                table.get(next..)?;
            }
        }
        None => end,
    };
    (table.len() >= length).then_some(Answer { status, length })
}

#[cfg(test)]
mod tests {
    use super::{Answer, answer};

    #[test]
    fn an_answer_is_whole_or_it_is_none() {
        for (signs, status) in [
            ("HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello", 200),
            ("HTTP/1.1 204 No Content\r\ndate: today\r\n\r\n", 204),
            ("HTTP/1.1 200 OK\r\ntransfer-encoding: chunked\r\n\r\n3\r\nabc\r\n0\r\n\r\n", 200),
        ] {
            let length = signs.len();
            for cut in 0..length {
                assert_eq!(answer(&signs.as_bytes()[..cut]), None, "{cut}");
            }
            let more = signs.to_owned() + "HTTP/1.1 500";
            assert_eq!(answer(more.as_bytes()), Some(Answer { status, length }));
        }
    }
}

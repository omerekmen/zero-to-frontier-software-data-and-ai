//! A visitor: one connection, and one question after the other.

use std::io::{self, ErrorKind, Read, Write};
use std::net::TcpStream;

pub struct Visitor {
    stream: TcpStream,
    data: Vec<u8>,
}

impl Visitor {
    pub fn new(port: u16) -> io::Result<Self> {
        let stream = TcpStream::connect(("127.0.0.1", port))?;
        stream.set_nodelay(true)?;
        Ok(Self { stream, data: Vec::new() })
    }

    /// Waits until the whole answer is here, and returns its status and its body.
    pub fn ask(&mut self, path: &str) -> io::Result<(u16, &[u8])> {
        let question = format!("GET {path} HTTP/1.1\r\nHost: rides.example\r\n\r\n");
        self.stream.write_all(question.as_bytes())?;
        self.data.clear();
        let mut room = [0; 16_384];
        loop {
            if let Some((status, begin, end)) = frame(&self.data)
                && self.data.len() >= end
            {
                return Ok((status, &self.data[begin..end]));
            }
            match self.stream.read(&mut room)? {
                0 => return Err(ErrorKind::UnexpectedEof.into()),
                size => self.data.extend(&room[..size]),
            }
        }
    }
}

/// The status of an answer, and where its body begins and ends.
fn frame(data: &[u8]) -> Option<(u16, usize, usize)> {
    let begin = data.windows(4).position(|four| four == b"\r\n\r\n")? + 4;
    let head = str::from_utf8(&data[..begin]).ok()?;
    let length = head.lines().find_map(|line| line.strip_prefix("Content-Length: "))?;
    Some((head.get(9..12)?.parse().ok()?, begin, begin + length.parse::<usize>().ok()?))
}

//! A letter means the same, wherever the line cuts it.

#![allow(clippy::unwrap_used)]

use letters::{Body, LONGEST_HEAD, Line, Unreadable, date};
use std::collections::VecDeque;
use std::io;
use std::pin::Pin;
use std::task::{Context, Poll};
use tokio::io::{AsyncRead, AsyncWrite, ReadBuf};

/// A line on which everything has arrived already, but in these pieces. It remembers our answers.
struct Pieces {
    arrive: VecDeque<Vec<u8>>,
    heard: Vec<u8>,
}

impl AsyncRead for Pieces {
    fn poll_read(
        mut self: Pin<&mut Self>,
        _: &mut Context<'_>,
        into: &mut ReadBuf<'_>,
    ) -> Poll<io::Result<()>> {
        if let Some(mut piece) = self.arrive.pop_front() {
            let rest = piece.split_off(piece.len().min(into.remaining()));
            into.put_slice(&piece);
            if !rest.is_empty() {
                self.arrive.push_front(rest);
            }
        }
        Poll::Ready(Ok(()))
    }
}

impl AsyncWrite for Pieces {
    fn poll_write(
        mut self: Pin<&mut Self>,
        _: &mut Context<'_>,
        signs: &[u8],
    ) -> Poll<io::Result<usize>> {
        self.heard.extend_from_slice(signs);
        Poll::Ready(Ok(signs.len()))
    }

    fn poll_flush(self: Pin<&mut Self>, _: &mut Context<'_>) -> Poll<io::Result<()>> {
        Poll::Ready(Ok(()))
    }

    fn poll_shutdown(self: Pin<&mut Self>, _: &mut Context<'_>) -> Poll<io::Result<()>> {
        Poll::Ready(Ok(()))
    }
}

type Read = Vec<Result<(String, Vec<u8>), Unreadable>>;

/// Reads all letters on a line, up to the first one that makes no sense.
async fn all(pieces: Vec<Vec<u8>>) -> Read {
    let mut line = Line::new(Pieces { arrive: pieces.into(), heard: vec![] });
    let mut read = vec![];
    while line.begins().await {
        let letter = async {
            let head = line.head().await?;
            let body = line.body(&head, 1_000).await?;
            Ok((format!("{} {}", head.method, head.path), body.to_vec()))
        };
        let letter = letter.await;
        let stop = letter.is_err();
        read.push(letter);
        if stop {
            break;
        }
    }
    read
}

/// In one piece, in two pieces cut at every place, and sign by sign: it is always the same.
async fn wherever_it_is_cut(signs: &str) -> Read {
    let signs = signs.as_bytes();
    let whole = all(vec![signs.to_vec()]).await;
    for cut in 1..signs.len() {
        let (one, two) = signs.split_at(cut);
        assert_eq!(all(vec![one.to_vec(), two.to_vec()]).await, whole, "cut at {cut}");
    }
    assert_eq!(all(signs.iter().map(|&sign| vec![sign]).collect()).await, whole, "sign by sign");
    whole
}

async fn fine(signs: &str) -> Vec<(String, Vec<u8>)> {
    wherever_it_is_cut(signs).await.into_iter().map(Result::unwrap).collect()
}

/// Something is wrong with the last letter on this line.
async fn wrong(signs: &str) -> Unreadable {
    wherever_it_is_cut(signs).await.pop().unwrap().unwrap_err()
}

#[tokio::test]
async fn three_letters_on_one_line_are_three_letters() {
    let line = "GET /things HTTP/1.1\r\nhost: rides\r\n\r\n\
                POST /things/3/bring HTTP/1.1\r\nHost: rides\r\nContent-Length: 16\r\n\r\n{\"ring\":\"Costa\"}\
                PUT /things/3/photo HTTP/1.1\r\nhost: rides\r\nTransfer-Encoding: chunked\r\n\r\n\
                5\r\nblack\r\n9;what=ever\r\n umbrella\r\n0\r\ncolour: black\r\n\r\n";
    let read = fine(line).await;
    let expected = [
        ("GET /things", ""),
        ("POST /things/3/bring", "{\"ring\":\"Costa\"}"),
        ("PUT /things/3/photo", "black umbrella"),
    ];
    assert_eq!(read, expected.map(|(wish, rest)| (wish.to_owned(), rest.as_bytes().to_vec())));
}

#[tokio::test]
async fn an_empty_line_too_many_is_no_letter() {
    let read = fine("\r\n\r\nGET / HTTP/1.1\r\nhost: rides\r\n\r\n\r\n").await;
    assert_eq!(read, [("GET /".to_owned(), vec![])]);
}

#[tokio::test]
async fn if_there_is_any_doubt_nobody_guesses() {
    let doubtful = [
        // where does it end? Two counts, a count and pieces, or something that is no number
        "content-length: 3\r\ncontent-length: 4\r\n\r\nabcd",
        "content-length: 3\r\ncontent-length: 3\r\n\r\nabc",
        "content-length: 3\r\ntransfer-encoding: chunked\r\n\r\n0\r\n\r\n",
        "content-length: +3\r\n\r\nabc",
        "content-length: 3 \r\ncontent-length : 4\r\n\r\nabc",
        "content-length: 0x3\r\n\r\nabc",
        "content-length: -3\r\n\r\nabc",
        "content-length: 3,3\r\n\r\nabc",
        "content-length:\r\n\r\nabc",
        "content-length: 99999999999999999999\r\n\r\nabc",
        "transfer-encoding: chunked, gzip\r\n\r\n0\r\n\r\n",
        "transfer-encoding: chunked\r\ntransfer-encoding: chunked\r\n\r\n0\r\n\r\n",
        // a piece that is not as long as it says, or a number that is none
        "transfer-encoding: chunked\r\n\r\n3\r\nabcd\r\n0\r\n\r\n",
        "transfer-encoding: chunked\r\n\r\n+3\r\nabc\r\n0\r\n\r\n",
        "transfer-encoding: chunked\r\n\r\n0x3\r\nabc\r\n0\r\n\r\n",
        "transfer-encoding: chunked\r\n\r\n3\nabc\r\n0\r\n\r\n",
        "transfer-encoding: chunked\r\n\r\n3;a=\n\r\nabc\r\n0\r\n\r\n",
        "transfer-encoding: chunked\r\n\r\n\r\nabc\r\n0\r\n\r\n",
        // where does a line end, and where does a name?
        "x: 1\ny: 2\r\n\r\n",
        "x: 1\ry: 2\r\n\r\n",
        "x: 1\r\n and more\r\n\r\n",
        "x : 1\r\n\r\n",
        "x\r\n\r\n",
        ": 1\r\n\r\n",
        "x: \0\r\n\r\n",
        "host: another\r\n\r\n",
    ];
    for fields in doubtful {
        let why = wrong(&format!("POST / HTTP/1.1\r\nhost: rides\r\n{fields}")).await;
        assert!(matches!(why, Unreadable::Doubtful(_)), "{fields:?}: {why:?}");
    }
    for first in
        ["GET /", "GET  / HTTP/1.1", "GET / HTTP/1.1 ", " GET / HTTP/1.1", "GET things HTTP/1.1"]
    {
        let why = wrong(&format!("{first}\r\nhost: rides\r\n\r\n")).await;
        assert!(matches!(why, Unreadable::Doubtful(_)), "{first:?}: {why:?}");
    }
    assert!(matches!(wrong("GET / HTTP/1.1\r\n\r\n").await, Unreadable::Doubtful(_)), "no house");
}

#[tokio::test]
async fn what_we_do_not_know_we_say_so() {
    let letter = |fields: &str| format!("POST / HTTP/1.1\r\nhost: rides\r\n{fields}\r\n");
    assert_eq!(wrong(&letter("transfer-encoding: gzip, chunked\r\n")).await, Unreadable::Packed);
    assert_eq!(wrong("GET / HTTP/3.7\r\nhost: rides\r\n\r\n").await, Unreadable::Version);
    assert_eq!(wrong(&letter("content-length: 1001\r\n")).await, Unreadable::LongBody);
    let pieces = "transfer-encoding: chunked\r\n\r\n3e8\r\n".to_owned() + &"x".repeat(1_000);
    let why = wrong(&format!("POST / HTTP/1.1\r\nhost: rides\r\n{pieces}\r\n1\r\nx\r\n")).await;
    assert_eq!(why, Unreadable::LongBody);
    let why = all(vec![letter(&format!("x: {}\r\n", "x".repeat(8_200))).into()]).await;
    assert_eq!(why, [Err(Unreadable::LongHead)]);
}

#[tokio::test]
async fn at_the_limit_it_is_still_the_same() {
    for (length, fits) in [(LONGEST_HEAD, true), (LONGEST_HEAD + 1, false)] {
        let head = "GET / HTTP/1.1\r\nhost: rides\r\nx: ";
        let signs = format!("{head}{}\r\n\r\n", "x".repeat(length - head.len()));
        for cut in length - 4..signs.len() {
            let (one, two) = signs.split_at(cut);
            let read = all(vec![one.into(), two.into()]).await;
            assert_eq!(read[0].is_ok(), fits, "{length} signs, cut at {cut}: {read:?}");
        }
    }
    for wrong in [100, LONGEST_HEAD + 2, LONGEST_HEAD + 3, LONGEST_HEAD + 100] {
        let mut signs =
            format!("GET / HTTP/1.1\r\nhost: rides\r\nx: {}\r\n\r\n", "x".repeat(9_000));
        signs.replace_range(wrong..=wrong, "\n"); // too long, and half a line end as well
        let whole = all(vec![signs.clone().into()]).await;
        for cut in (1..signs.len()).step_by(100).chain(LONGEST_HEAD..LONGEST_HEAD + 8) {
            let (one, two) = signs.split_at(cut);
            assert_eq!(all(vec![one.into(), two.into()]).await, whole, "cut at {cut}");
        }
    }
}

#[tokio::test]
async fn half_a_letter_is_no_letter() {
    for half in ["GET / HT", "POST / HTTP/1.1\r\nhost: rides\r\ncontent-length: 5\r\n\r\nabc"] {
        assert_eq!(wrong(half).await, Unreadable::Torn);
    }
}

#[tokio::test]
async fn whoever_asks_first_hears_go_on() {
    let head = "PUT / HTTP/1.1\r\nhost: rides\r\nexpect: 100-continue\r\ncontent-length: ";
    for (count, hears) in [("3", "HTTP/1.1 100 Continue\r\n\r\n"), ("1001", "")] {
        let arrive = [format!("{head}{count}\r\n\r\n").into_bytes(), b"abc".to_vec()].into();
        let mut line = Line::new(Pieces { arrive, heard: vec![] });
        let head = line.head().await.unwrap();
        assert_eq!(head.body, Body::Counted(count.parse().unwrap()));
        assert_eq!(line.body(&head, 1_000).await.is_ok(), !hears.is_empty());
        assert_eq!(line.stream().heard, hears.as_bytes());
    }
}

#[test]
fn the_date_is_the_one_of_the_standard() {
    assert_eq!(date(784_111_777), "Sun, 06 Nov 1994 08:49:37 GMT"); // the example of RFC 9110
    assert_eq!(date(0), "Thu, 01 Jan 1970 00:00:00 GMT");
    assert_eq!(date(951_782_400), "Tue, 29 Feb 2000 00:00:00 GMT");
    assert_eq!(date(1_798_529_040), "Tue, 29 Dec 2026 07:24:00 GMT");
}

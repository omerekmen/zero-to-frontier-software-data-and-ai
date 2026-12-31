//! The language of Redis. Every part says first how long it is.

use std::io;

/// What Redis says.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Answer {
    /// A word such as `OK`.
    Word(String),
    /// A number.
    Number(i64),
    /// A text, or any other bytes.
    Text(Vec<u8>),
    /// There is nothing here.
    Nothing,
    /// A few answers in one.
    Many(Vec<Answer>),
    /// Redis does not want to do this, and it says why.
    No(String),
}

/// `*2` means that two parts come, and `$3` that the next one has three bytes.
#[must_use]
pub fn command(words: &[&[u8]]) -> Vec<u8> {
    let mut told = format!("*{}\r\n", words.len()).into_bytes();
    for word in words {
        told.extend(format!("${}\r\n", word.len()).as_bytes());
        told.extend_from_slice(word);
        told.extend(b"\r\n");
    }
    told
}

impl Answer {
    /// Reads one answer, and moves `rest` behind it. `None` means that it is not here completely.
    ///
    /// # Errors
    /// If this is not the language of Redis.
    pub fn read(rest: &mut &[u8]) -> io::Result<Option<Self>> {
        let before = *rest;
        let answer = Self::part(rest);
        if !matches!(answer, Ok(Some(_))) {
            *rest = before;
        }
        answer
    }

    fn part(rest: &mut &[u8]) -> io::Result<Option<Self>> {
        let Some(end) = rest.windows(2).position(|two| two == b"\r\n") else { return Ok(None) };
        let (line, behind) = (&rest[..end], &rest[end + 2..]);
        *rest = behind;
        let odd = || io::Error::from(io::ErrorKind::InvalidData);
        let (&kind, line) = line.split_first().ok_or_else(odd)?;
        let line = str::from_utf8(line).map_err(|_| odd())?;
        let long = || line.parse::<i64>().map_err(|_| odd());
        Ok(Some(match kind {
            b'+' => Self::Word(line.to_owned()),
            b'-' => Self::No(line.to_owned()),
            b':' => Self::Number(long()?),
            b'$' | b'*' if long()? < 0 => Self::Nothing,
            b'$' => {
                let long = usize::try_from(long()?).map_err(|_| odd())?;
                if rest.len() < long + 2 {
                    return Ok(None);
                }
                let text = rest[..long].to_vec();
                *rest = &rest[long + 2..];
                Self::Text(text)
            }
            b'*' => {
                let mut many = vec![];
                for _ in 0..long()? {
                    let Some(answer) = Self::part(rest)? else { return Ok(None) };
                    many.push(answer);
                }
                Self::Many(many)
            }
            _ => return Err(odd()),
        }))
    }
}

#[cfg(test)]
mod tests {
    use super::{Answer, command};

    #[test]
    fn a_question() {
        assert_eq!(command(&[b"GET", b"hotel"]), b"*2\r\n$3\r\nGET\r\n$5\r\nhotel\r\n");
    }

    #[test]
    fn answers_may_come_in_pieces() {
        let told = b"$3\r\n148\r\n*3\r\n:9\r\n$-1\r\n+OK\r\n-ERR no\r\n";
        let all = [
            Answer::Text(b"148".to_vec()),
            Answer::Many(vec![Answer::Number(9), Answer::Nothing, Answer::Word("OK".into())]),
            Answer::No("ERR no".into()),
        ];
        for cut in 0..=told.len() {
            let mut rest = &told[..cut];
            let mut seen = vec![];
            while let Some(answer) = Answer::read(&mut rest).expect("our language") {
                seen.push(answer);
            }
            assert_eq!(seen, all[..seen.len()]);
            assert_eq!(seen.len() == 3, cut == told.len());
        }
    }

    #[test]
    fn another_language() {
        assert!(Answer::read(&mut b"HTTP/1.1 200 OK\r\n".as_slice()).is_err());
    }
}

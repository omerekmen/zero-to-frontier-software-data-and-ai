//! A request from a stranger. Nothing is copied, and nothing is guessed.

/// How the body ends. There is no case for "both", so nobody can ever ask about it.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Ending {
    Length(usize),
    Chunks,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Refused {
    NoRequest,
    NoHeader,
    NoHost,
    TwoHosts,
    TwoEndings,
    NoLength,
    TooManyHeaders,
}

const MOST_HEADERS: usize = 64;

/// Everything in front of the body.
#[derive(Debug)]
pub struct Head<'a> {
    pub method: &'a str,
    pub target: &'a str,
    pub host: &'a str,
    pub ending: Ending,
    /// So many bytes belong to the head, and then the body begins.
    pub size: usize,
    headers: [(&'a str, &'a str); MOST_HEADERS],
    number: usize,
}

impl<'a> Head<'a> {
    /// `None` means: nothing is wrong so far, but the rest has not arrived yet.
    pub fn read(data: &'a [u8]) -> Result<Option<Self>, Refused> {
        let mut rest = data;
        let Some(first) = next_line(&mut rest) else { return Ok(None) };
        let mut parts = text(first).ok_or(Refused::NoRequest)?.split(' ');
        let (method, target) = match [parts.next(), parts.next(), parts.next(), parts.next()] {
            [Some(method), Some(target), Some("HTTP/1.1"), None]
                if is_name(method) && target.starts_with('/') =>
            {
                (method, target)
            }
            _ => return Err(Refused::NoRequest),
        };
        let mut headers = [("", ""); MOST_HEADERS];
        let mut number = 0;
        let (mut host, mut ending) = (None, None);
        loop {
            let Some(line) = next_line(&mut rest) else { return Ok(None) };
            if line.is_empty() {
                break;
            }
            let line = text(line).ok_or(Refused::NoHeader)?;
            let (name, value) = line.split_once(':').ok_or(Refused::NoHeader)?;
            let value = value.trim_matches([' ', '\t']);
            if !is_name(name) {
                return Err(Refused::NoHeader);
            }
            if name.eq_ignore_ascii_case("host") && host.replace(value).is_some() {
                return Err(Refused::TwoHosts);
            }
            if let Some(new) = read_ending(name, value)?
                && ending.replace(new).is_some()
            {
                return Err(Refused::TwoEndings);
            }
            *headers.get_mut(number).ok_or(Refused::TooManyHeaders)? = (name, value);
            number += 1;
        }
        Ok(Some(Self {
            method,
            target,
            host: host.ok_or(Refused::NoHost)?,
            ending: ending.unwrap_or(Ending::Length(0)),
            size: data.len() - rest.len(),
            headers,
            number,
        }))
    }

    pub fn header(&self, name: &str) -> Option<&'a str> {
        let mut headers = self.headers[..self.number].iter();
        headers.find(|(other, _)| other.eq_ignore_ascii_case(name)).map(|(_, value)| *value)
    }
}

/// The next line without its end, or nothing if its end has not arrived yet.
fn next_line<'a>(rest: &mut &'a [u8]) -> Option<&'a [u8]> {
    let end = rest.windows(2).position(|pair| pair == b"\r\n")?;
    let line = &rest[..end];
    *rest = &rest[end + 2..];
    Some(line)
}

/// Bytes as text, if there is no other end of a line hidden in them.
fn text(line: &[u8]) -> Option<&str> {
    let clean = line.iter().all(|byte| !matches!(byte, b'\r' | b'\n' | 0));
    if clean { str::from_utf8(line).ok() } else { None }
}

fn is_name(name: &str) -> bool {
    !name.is_empty()
        && name.bytes().all(|b| b.is_ascii_alphanumeric() || b"!#$%&'*+-.^_`|~".contains(&b))
}

fn read_ending(name: &str, value: &str) -> Result<Option<Ending>, Refused> {
    if name.eq_ignore_ascii_case("transfer-encoding") {
        let chunks = value.eq_ignore_ascii_case("chunked");
        return if chunks { Ok(Some(Ending::Chunks)) } else { Err(Refused::NoLength) };
    }
    if !name.eq_ignore_ascii_case("content-length") {
        return Ok(None);
    }
    let digits = !value.is_empty() && value.bytes().all(|byte| byte.is_ascii_digit());
    let length = if digits { value.parse().ok() } else { None };
    length.map(|length| Some(Ending::Length(length))).ok_or(Refused::NoLength)
}

#[cfg(test)]
mod tests {
    use super::*;

    const REQUEST: &[u8] =
        b"POST /rides HTTP/1.1\r\nHost: rides.example\r\nContent-Length: 9\r\n\r\n{\"km\": 4}";

    #[test]
    fn a_request_can_be_cut_at_every_place() {
        let whole = Head::read(REQUEST).unwrap().unwrap();
        assert_eq!((whole.method, whole.target, whole.host), ("POST", "/rides", "rides.example"));
        assert_eq!(
            (whole.ending, whole.header("HOST")),
            (Ending::Length(9), Some("rides.example"))
        );
        assert_eq!(&REQUEST[whole.size..], b"{\"km\": 4}");
        for cut in 0..whole.size {
            assert!(Head::read(&REQUEST[..cut]).unwrap().is_none());
        }
    }

    #[test]
    fn whoever_is_unclear_gets_a_refusal() {
        for (lines, reason) in [
            ("Content-Length: 5\r\nTransfer-Encoding: chunked\r\n", Refused::TwoEndings),
            ("Content-Length: 5\r\nContent-Length: 5\r\n", Refused::TwoEndings),
            ("Content-Length: +5\r\n", Refused::NoLength),
            ("Content-Length: 99999999999999999999\r\n", Refused::NoLength),
            ("Transfer-Encoding: gzip\r\n", Refused::NoLength),
            ("Host: museum.test\r\n", Refused::TwoHosts),
            ("Name : Ana\r\n", Refused::NoHeader),
            ("Name: Ana\r\n and more\r\n", Refused::NoHeader),
            ("Name: Ana\nAdmin: yes\r\n", Refused::NoHeader),
        ] {
            let data = format!("GET / HTTP/1.1\r\nHost: rides.example\r\n{lines}\r\n");
            assert_eq!(Head::read(data.as_bytes()).unwrap_err(), reason, "{lines}");
        }
        assert_eq!(Head::read(b"GET / HTTP/1.1\r\n\r\n").unwrap_err(), Refused::NoHost);
    }
}

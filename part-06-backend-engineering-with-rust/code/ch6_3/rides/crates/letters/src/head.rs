//! The head of a letter. Here it is decided how long the rest is.

use crate::Unreadable::{self, Doubtful, Packed, Version};

/// So many fields are enough for everybody.
const MOST_FIELDS: usize = 100;

/// How long is the rest of the letter?
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Body {
    /// There is no rest.
    Nothing,
    /// Somebody has counted it.
    Counted(usize),
    /// Nobody knows it yet. It comes in pieces, and each of them says how long it is.
    InPieces,
}

impl Body {
    pub(crate) fn is_longer_than(self, longest: usize) -> bool {
        matches!(self, Self::Counted(count) if count > longest)
    }
}

/// Everything above the empty line.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Head {
    /// What does he want to do?
    pub method: String,
    /// And with what?
    pub path: String,
    /// The fields, with their names in small letters.
    pub fields: Vec<(String, String)>,
    /// How long is the rest?
    pub body: Body,
    /// May the line stay open for another letter?
    pub stays: bool,
    /// Does he want to hear *go on* before he sends the rest?
    pub asks_first: bool,
}

impl Head {
    /// The only value of this field. If it stands there twice, nobody knows which one is meant.
    #[must_use]
    pub fn field(&self, name: &str) -> Option<&str> {
        let mut values = values(&self.fields, name);
        values.next().filter(|_| values.next().is_none())
    }
}

fn values<'a>(fields: &'a [(String, String)], name: &str) -> impl Iterator<Item = &'a str> {
    fields.iter().filter(move |(other, _)| other == name).map(|(_, value)| value.as_str())
}

/// Is a word, as the standard means it (RFC 9110, 5.6.2)?
fn is_token(word: &[u8]) -> bool {
    !word.is_empty()
        && word.iter().all(|c| c.is_ascii_alphanumeric() || b"!#$%&'*+-.^_`|~".contains(c))
}

/// Nobody has to wait for the end of the head if there is already something wrong with it.
pub fn no_doubt_yet(signs: &[u8]) -> Result<(), Unreadable> {
    let alone =
        |two: &[u8]| two[0] != b'\r' && two[1] == b'\n' || two[0] == b'\r' && two[1] != b'\n';
    if signs.first() == Some(&b'\n') || signs.windows(2).any(alone) {
        return Err(Doubtful("a line does not end as it should"));
    }
    Ok(())
}

/// One field: a name, a colon, and a value.
pub fn field(row: &[u8]) -> Result<(String, String), Unreadable> {
    let colon = row.iter().position(|&c| c == b':').ok_or(Doubtful("a field without a colon"))?;
    let (name, value) = (&row[..colon], &row[colon + 1..]);
    if !is_token(name) {
        return Err(Doubtful("the name of a field is no word")); // also if a space follows it
    }
    if value.iter().any(|c| c.is_ascii_control() && *c != b'\t') {
        return Err(Doubtful("a sign in a field that nobody can see"));
    }
    let value = str::from_utf8(value).map_err(|_| Doubtful("a field is no text"))?;
    let name = String::from_utf8_lossy(name).to_ascii_lowercase();
    Ok((name, value.trim_matches([' ', '\t']).to_owned()))
}

/// Reads everything above the empty line.
pub fn read(signs: &[u8]) -> Result<Head, Unreadable> {
    no_doubt_yet(signs)?;
    let mut rows = signs.split(|&c| c == b'\n').map(|row| row.strip_suffix(b"\r").unwrap_or(row));
    let first: Vec<&[u8]> = rows.next().unwrap_or_default().split(|&c| c == b' ').collect();
    let &[method, path, version] = first.as_slice() else {
        return Err(Doubtful("the first line has not three words"));
    };
    if !is_token(method) || !path.starts_with(b"/") || !path.iter().all(u8::is_ascii_graphic) {
        return Err(Doubtful("the first line is no wish"));
    }
    let new = match version {
        b"HTTP/1.1" => true,
        b"HTTP/1.0" => false,
        other if other.starts_with(b"HTTP/") => return Err(Version),
        _ => return Err(Doubtful("the first line is no wish")),
    };
    let fields = rows.map(field).collect::<Result<Vec<_>, _>>()?;
    if fields.len() > MOST_FIELDS {
        return Err(Unreadable::LongHead);
    }
    let hosts = values(&fields, "host").count();
    if hosts > 1 || new && hosts == 0 {
        return Err(Doubtful("for which house is it?"));
    }
    let body = how_long(&fields, new)?;
    let says = |name, word: &str| {
        let words = values(&fields, name).flat_map(|value| value.split(','));
        words.into_iter().any(|other| other.trim().eq_ignore_ascii_case(word))
    };
    let stays = if new { !says("connection", "close") } else { says("connection", "keep-alive") };
    let asks_first = new && body != Body::Nothing && says("expect", "100-continue");
    let text = |word| String::from_utf8_lossy(word).into_owned();
    Ok(Head { method: text(method), path: text(path), body, stays, asks_first, fields })
}

/// How long is the rest? This is the most dangerous question of all. If two readers give two
/// answers, one of them takes the end of this letter for the beginning of the next one.
fn how_long(fields: &[(String, String)], new: bool) -> Result<Body, Unreadable> {
    let counts: Vec<&str> = values(fields, "content-length").collect();
    let ways: Vec<String> = values(fields, "transfer-encoding")
        .flat_map(|value| value.split(','))
        .map(|way| way.trim().to_ascii_lowercase())
        .collect();
    let ways: Vec<&str> = ways.iter().map(String::as_str).collect();
    match (counts.as_slice(), ways.as_slice()) {
        ([], []) => Ok(Body::Nothing),
        ([count], []) => number(count.as_bytes(), 10).map(Body::Counted),
        (_, []) => Err(Doubtful("it says twice how long it is")),
        ([_, ..], _) => Err(Doubtful("it is counted, and it comes in pieces")),
        ([], ["chunked"]) if new => Ok(Body::InPieces),
        ([], [other @ .., "chunked"]) if new && !other.contains(&"chunked") => Err(Packed),
        _ => Err(Doubtful("it is not clear how it is packed")),
    }
}

/// The line in front of a piece: how long is it? Whatever follows a semicolon means nothing to us.
pub fn size(row: &[u8]) -> Result<usize, Unreadable> {
    if row.iter().any(|c| c.is_ascii_control() && *c != b'\t') {
        return Err(Doubtful("a sign in front of a piece that nobody can see"));
    }
    let digits = match row.iter().position(|&c| c == b';') {
        Some(end) => row[..end].trim_ascii_end(),
        None => row,
    };
    number(digits, 16)
}

/// Digits, and nothing else: no sign in front, no spaces, and not more than a machine can count.
fn number(digits: &[u8], base: u32) -> Result<usize, Unreadable> {
    let only_digits = digits.iter().all(|&c| char::from(c).is_digit(base));
    let text = str::from_utf8(digits).ok().filter(|text| only_digits && text.len() <= 15);
    text.and_then(|text| usize::from_str_radix(text, base).ok())
        .ok_or(Doubtful("this is no number"))
}

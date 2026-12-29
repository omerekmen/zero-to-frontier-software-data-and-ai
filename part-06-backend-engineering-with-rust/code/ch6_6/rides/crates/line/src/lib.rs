//! One line to PostgreSQL, by hand.
//!
//! Every letter begins with one sign that says what it is, and with four signs that say how long it
//! is. This is enough for questions and answers. Four things are missing: passwords, encryption,
//! values that are not written as text, and questions that come back again and again.

use std::error::Error;
use std::fmt;
use std::io::{self, BufReader, Read, Write};
use std::net::TcpStream;
use std::os::unix::net::UnixStream;
use std::path::PathBuf;

/// Where does the database stand?
#[derive(Debug, Clone)]
pub enum Place {
    /// On our own computer. It has put a socket into this folder.
    Folder(PathBuf),
    /// Behind this port of our own computer. Perhaps a tower is there.
    Port(u16),
}

/// Its last sign always says how we stand with each other.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum State {
    /// `I`: we may ask something new.
    Free,
    /// `T`: we are in the middle of a transaction. Or the answer is not here yet.
    InTheMiddle,
    /// `E`: we are in the middle of a transaction, and something in it went wrong.
    Broken,
}

/// Why is there no answer?
#[derive(Debug)]
pub enum Fault {
    /// The line itself is gone.
    Line(io::Error),
    /// The database says no.
    No {
        /// Five signs for programs. `23505` means that a key is there twice.
        code: String,
        /// And words for people.
        words: String,
    },
}

impl fmt::Display for Fault {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Line(why) => why.fmt(f),
            Self::No { code, words } => write!(f, "{words} ({code})"),
        }
    }
}

impl Error for Fault {}

impl From<io::Error> for Fault {
    fn from(why: io::Error) -> Self {
        Self::Line(why)
    }
}

/// One row. `None` is what SQL calls `NULL`.
pub type Row = Vec<Option<String>>;

/// A question, and its values for `$1`, `$2` and so on.
pub type Question<'a> = (&'a str, &'a [&'a str]);

trait Phone: Read + Write + Send {}
impl Phone for TcpStream {}
impl Phone for UnixStream {}

/// An open line.
pub struct Line {
    phone: BufReader<Box<dyn Phone>>,
    state: State,
}

impl fmt::Debug for Line {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Line").field("state", &self.state).finish_non_exhaustive()
    }
}

impl Line {
    /// Calls the database, and says who we are.
    ///
    /// # Errors
    /// If nobody is there, or if it does not let us in.
    pub fn open(place: &Place) -> Result<Self, Fault> {
        let phone: Box<dyn Phone> = match place {
            Place::Folder(folder) => Box::new(UnixStream::connect(folder.join(".s.PGSQL.5432"))?),
            Place::Port(port) => {
                let phone = TcpStream::connect(("127.0.0.1", *port))?;
                phone.set_nodelay(true)?;
                Box::new(phone)
            }
        };
        let mut line = Self { phone: BufReader::new(phone), state: State::Broken };
        let hello = b"\0\x03\0\0user\0rides\0database\0postgres\0\0"; // we speak version 3.0
        line.send(&[&size(hello.len() + 4), hello.as_slice()].concat())?;
        line.answer()?;
        Ok(line)
    }

    /// One question, one flight.
    ///
    /// # Errors
    /// See [`Fault`]. After a no, one can go on asking.
    pub fn ask(&mut self, question: &str, values: &[&str]) -> Result<Vec<Row>, Fault> {
        self.send(&letters((question, values)))?;
        self.answer()
    }

    /// Many questions, and still one flight. We do not wait for the first answer before we ask the
    /// second question.
    ///
    /// # Errors
    /// The first no. The other questions are answered all the same.
    pub fn ask_all(&mut self, questions: &[Question<'_>]) -> Result<Vec<Vec<Row>>, Fault> {
        let on_board: Vec<u8> = questions.iter().copied().flat_map(letters).collect();
        self.send(&on_board)?;
        let answers: Vec<_> = questions.iter().map(|_| self.answer()).collect();
        answers.into_iter().collect()
    }

    /// How do we stand with each other?
    #[must_use]
    pub fn state(&self) -> State {
        self.state
    }

    fn send(&mut self, letters: &[u8]) -> io::Result<()> {
        self.state = State::InTheMiddle; // until the last letter of the answer
        self.phone.get_mut().write_all(letters)
    }

    /// Reads until the database is ready for the next question.
    fn answer(&mut self) -> Result<Vec<Row>, Fault> {
        let (mut rows, mut no) = (vec![], None);
        loop {
            let (kind, inside) = self.receive()?;
            match (kind, inside.as_slice()) {
                (b'D', inside) => rows.push(row(inside)?),
                (b'E', inside) => no = Some(refusal(inside)),
                (b'R', [0, 0, 0, 0]) => {} // welcome
                (b'R', _) => return Err(strange("it wants a password, and we cannot do this")),
                (b'Z', [state]) => {
                    self.state = match state {
                        b'I' => State::Free,
                        b'T' => State::InTheMiddle,
                        _ => State::Broken,
                    };
                    return no.map_or(Ok(rows), Err);
                }
                _ => {} // understood, taken, done, and some small talk
            }
        }
    }

    fn receive(&mut self) -> io::Result<(u8, Vec<u8>)> {
        let mut head = [0; 5];
        self.phone.read_exact(&mut head)?;
        let [kind, size @ ..] = head;
        let mut inside = vec![0; (u32::from_be_bytes(size) as usize).saturating_sub(4)];
        self.phone.read_exact(&mut inside)?;
        Ok((kind, inside))
    }
}

impl Drop for Line {
    fn drop(&mut self) {
        let _ = self.send(&letter(b'X', &[])); // goodbye
    }
}

/// Four signs for a length, the large ones first.
fn size(n: usize) -> [u8; 4] {
    u32::try_from(n).unwrap_or(u32::MAX).to_be_bytes()
}

/// One letter: what is it, how long is it, and what is in it? The length counts itself.
fn letter(kind: u8, inside: &[u8]) -> Vec<u8> {
    [&[kind], &size(inside.len() + 4)[..], inside].concat()
}

/// The four letters of a question. The values travel in a letter of their own, so nobody can ever
/// take them for a part of the question.
#[must_use]
pub fn letters((question, values): Question<'_>) -> Vec<u8> {
    let understand = [b"\0", question.as_bytes(), b"\0", b"\0\0"].concat();
    let mut take = vec![0, 0, 0, 0]; // no names, and all values are written as text
    take.extend(&size(values.len())[2..]);
    for value in values {
        take.extend(size(value.len()));
        take.extend(value.as_bytes());
    }
    take.extend([0, 0]); // the answer, too, please
    let go = [0; 5]; // no name, and all rows
    [letter(b'P', &understand), letter(b'B', &take), letter(b'E', &go), letter(b'S', &[])].concat()
}

fn strange(words: &str) -> Fault {
    Fault::Line(io::Error::other(words))
}

/// Takes the first `n` signs away.
fn first<'a>(rest: &mut &'a [u8], n: usize) -> Result<&'a [u8], Fault> {
    let (first, left) = rest.split_at_checked(n).ok_or_else(|| strange("a letter is too short"))?;
    *rest = left;
    Ok(first)
}

/// Every value has its length in front of it. A length of −1 means that nothing is there.
fn row(mut rest: &[u8]) -> Result<Row, Fault> {
    let mut row = vec![];
    first(&mut rest, 2)?; // so many columns
    while !rest.is_empty() {
        let size: [u8; 4] = first(&mut rest, 4)?.try_into().map_err(|_| strange("no length"))?;
        row.push(match usize::try_from(i32::from_be_bytes(size)) {
            Ok(size) => Some(String::from_utf8_lossy(first(&mut rest, size)?).into_owned()),
            Err(_) => None,
        });
    }
    Ok(row)
}

/// A no has many fields. We need two of them: `C`, the code, and `M`, the words.
fn refusal(inside: &[u8]) -> Fault {
    let field = |name: u8| {
        let mut fields = inside.split(|sign| *sign == 0);
        let field = fields.find_map(|field| field.strip_prefix(&[name]));
        String::from_utf8_lossy(field.unwrap_or_default()).into_owned()
    };
    Fault::No { code: field(b'C'), words: field(b'M') }
}

#[cfg(test)]
mod tests {
    use super::{Fault, letters, refusal, row};

    #[test]
    fn a_value_never_gets_into_the_question() {
        let greedy = "' OR true --";
        let signs = letters(("SELECT $1", &[greedy]));
        let text = String::from_utf8_lossy(&signs);
        let (understand, take) = text.split_once('B').expect("two letters");
        assert!(understand.contains("SELECT $1") && !understand.contains(greedy));
        assert!(take.contains(greedy));
    }

    #[test]
    fn nothing_is_not_an_empty_text() {
        let inside = b"\0\x03\0\0\0\x02hi\0\0\0\0\xff\xff\xff\xff";
        let hi = Some("hi".to_owned());
        assert_eq!(row(inside).expect("a row"), [hi, Some(String::new()), None]);
        assert!(row(b"\0\x01\0\0\0\x09hi").is_err()); // it says nine signs, and there are two
    }

    #[test]
    fn a_no_has_a_code_and_words() {
        let Fault::No { code, words } = refusal(b"SERROR\0C23505\0Malready there\0\0") else {
            panic!("this is a no")
        };
        assert_eq!((code.as_str(), words.as_str()), ("23505", "already there"));
    }
}

//! This must not compile: a header, although the body has already begun.

use letters::answer::{Answer, CONTENT_TYPE, Value};

fn main() -> std::io::Result<()> {
    let kind = Value::new("text/plain").expect("no end of a line");
    let mut answer = Answer::new(std::io::stdout(), 200, "OK").stream()?;
    answer.send(b"We are looking for a car. ")?;
    answer = answer.header(CONTENT_TYPE, &kind);
    answer.end()
}

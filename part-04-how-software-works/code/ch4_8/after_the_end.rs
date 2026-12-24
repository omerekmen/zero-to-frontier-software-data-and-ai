//! This must not compile: one more word, although the answer is over.

use letters::answer::Answer;

fn main() -> std::io::Result<()> {
    let mut answer = Answer::new(std::io::stdout(), 200, "OK").stream()?;
    answer.send(b"We are looking for a car. ")?;
    answer.end()?;
    answer.send(b"Ben comes in 4 minutes.")
}

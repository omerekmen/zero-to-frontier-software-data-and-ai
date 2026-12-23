//! tally [-n NUMBER] [FILE]...: counts equal lines, and prints the most frequent ones first.

use std::fs::File;
use std::io::{self, BufReader, BufWriter, ErrorKind, Write};
use std::process::ExitCode;
use tally::{Counts, count, top};

/// Understands the words behind the name of the program: how many lines, and from which files.
fn understand(mut words: impl Iterator<Item = String>) -> Result<(usize, Vec<String>), String> {
    let (mut n, mut files) = (usize::MAX, Vec::new());
    while let Some(word) = words.next() {
        if word == "-n" {
            let number = words.next().ok_or("-n needs a number")?;
            n = number.parse().map_err(|_| format!("'{number}' is not a number"))?;
        } else {
            files.push(word);
        }
    }
    if files.is_empty() {
        files.push("-".to_owned()); // the standard input
    }
    Ok((n, files))
}

fn show(counts: &Counts, n: usize) -> io::Result<()> {
    let mut out = BufWriter::new(io::stdout().lock());
    for (count, line) in top(counts, n) {
        write!(out, "{count:7} ")?;
        out.write_all(line)?;
        out.write_all(b"\n")?;
    }
    out.flush()
}

fn main() -> ExitCode {
    let (n, files) = match understand(std::env::args().skip(1)) {
        Ok(order) => order,
        Err(problem) => {
            eprintln!("tally: {problem}\nusage: tally [-n NUMBER] [FILE]...");
            return ExitCode::from(2);
        }
    };

    let mut status = ExitCode::SUCCESS;
    let mut counts = Counts::new();
    for name in &files {
        let done = match name.as_str() {
            "-" => count(io::stdin().lock(), &mut counts),
            _ => File::open(name).and_then(|file| count(BufReader::new(file), &mut counts)),
        };
        if let Err(problem) = done {
            eprintln!("tally: {name}: {problem}"); // and go on with the next file
            status = ExitCode::FAILURE;
        }
    }

    match show(&counts, n) {
        Ok(()) => status,
        Err(problem) if problem.kind() == ErrorKind::BrokenPipe => status, // nobody reads any more
        Err(problem) => {
            eprintln!("tally: {problem}");
            ExitCode::FAILURE
        }
    }
}

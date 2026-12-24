//! Prints the invoice for a file, or all lines that cannot be read.

use std::process::ExitCode;
use std::{env, fs};

use museum::invoice::invoice;
use museum::reading::read_rides;

fn main() -> ExitCode {
    let path = env::args().nth(1).expect("please name a file");
    let text = match fs::read_to_string(&path) {
        Ok(text) => text,
        Err(error) => {
            eprintln!("{path}: {error}");
            return ExitCode::FAILURE;
        }
    };
    match read_rides(&text) {
        Ok(rides) => print!("{}", invoice(&rides)),
        Err(problems) => {
            eprintln!("No invoice, because {path} has lines that cannot be read:");
            for (line, problem) in problems {
                eprintln!("line {line}: {problem}");
            }
            return ExitCode::FAILURE;
        }
    }
    ExitCode::SUCCESS
}

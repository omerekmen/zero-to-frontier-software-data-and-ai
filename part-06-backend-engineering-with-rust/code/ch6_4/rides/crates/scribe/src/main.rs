//! The scribe reads `promise/lost.proto` and writes `crates/proto/src/lost.rs`.
//!
//! He only comes if the promise has changed: `cargo run -p scribe`. What he has written is kept
//! with everything else, so everybody can read it, and nobody needs him for a build. A test looks
//! whether he should have come.

use std::error::Error;
use std::path::{Path, PathBuf};
use std::{env, fs, process};

type Outcome<T> = Result<T, Box<dyn Error>>;

fn main() -> Outcome<()> {
    fs::write(rust(), written()?)?;
    println!("I have written lost.rs");
    Ok(())
}

fn here() -> &'static Path {
    Path::new(env!("CARGO_MANIFEST_DIR"))
}

fn rust() -> PathBuf {
    here().join("../proto/src/lost.rs")
}

/// What should stand in the file.
fn written() -> Outcome<String> {
    let folder = env::temp_dir().join(format!("scribe-{}", process::id()));
    fs::create_dir_all(&folder)?;
    let names = protox::compile(["lost.proto"], [here().join("../../../promise")])?;
    let done = tonic_prost_build::configure().out_dir(&folder).compile_fds(names);
    let text = done.map_err(Into::into).and_then(|()| read(&folder.join("rides.lost.v1.rs")));
    fs::remove_dir_all(&folder)?;
    text
}

fn read(file: &Path) -> Outcome<String> {
    Ok(fs::read_to_string(file)?)
}

#[cfg(test)]
mod tests {
    use super::{read, rust, written};

    #[test]
    fn the_scribe_has_come_after_the_last_change() {
        let there = read(&rust()).expect("he has been here");
        let new = written().expect("he can read the promise");
        assert!(there == new, "the promise has changed: cargo run -p scribe");
    }
}

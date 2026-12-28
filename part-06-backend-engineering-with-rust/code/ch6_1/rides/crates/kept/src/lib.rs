//! First stored, then told.
//!
//! Lines are put on a truck, and the truck drives to the disk. It takes everything along that
//! lies there, so many people share one way. A [`Ticket`] says that a line lies on the truck.
//! A [`Receipt`] says that it has arrived, and nobody but this crate can write one:
//!
//! ```compile_fail
//! let receipt = kept::Receipt(());
//! ```

use std::fmt;
use std::fs::{File, OpenOptions};
use std::io::{self, Read, Write};
use std::path::Path;
use std::sync::{Condvar, Mutex, MutexGuard};

/// Your line lies on the truck. It is not at the disk yet.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Ticket(u64);

impl Ticket {
    /// The ticket of everything that stood in the file when we opened it.
    pub const EARLIER: Self = Self(0);
}

/// The disk has said yes. Now you may tell somebody.
#[derive(Debug)]
pub struct Receipt(());

/// The disk has said no. After this, nobody gets a receipt any more.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Broken;

impl fmt::Display for Broken {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("the disk did not store it")
    }
}

impl std::error::Error for Broken {}

/// The place where the lines wait for the truck.
#[derive(Debug, Default)]
struct Yard {
    lines: Vec<u8>, // everything that waits here
    put: u64,       // so many lines were ever put here
    stored: u64,    // and so many have arrived
    trips: u64,     // so often, the truck has driven
    away: bool,     // the truck is on its way
    broken: bool,
}

/// A file to which lines are only added, and never changed.
#[derive(Debug)]
pub struct Kept {
    file: File,
    yard: Mutex<Yard>,
    back: Condvar, // the truck is back
}

impl Kept {
    /// Opens the file, and gives back what stands in it. If the power has failed in the middle of
    /// a line, this line is cut off: nobody has ever got a receipt for it.
    ///
    /// # Errors
    /// If the file cannot be opened, read or cut.
    pub fn open(path: &Path) -> io::Result<(Self, String)> {
        let mut file = OpenOptions::new()
            .create(true)
            .read(true)
            .append(true)
            .open(path)?;
        let mut text = Vec::new();
        file.read_to_end(&mut text)?;
        let whole = text.iter().rposition(|&c| c == b'\n').map_or(0, |n| n + 1);
        if whole < text.len() {
            text.truncate(whole);
            file.set_len(whole as u64)?;
            file.sync_all()?;
        }
        let text = String::from_utf8(text).map_err(io::Error::other)?;
        let (yard, back) = (Mutex::default(), Condvar::new());
        Ok((Self { file, yard, back }, text))
    }

    /// Puts a line on the truck. This takes no time, and it promises nothing.
    pub fn put(&self, line: &str) -> Ticket {
        let mut yard = self.yard();
        yard.lines.extend_from_slice(line.as_bytes());
        yard.lines.push(b'\n');
        yard.put += 1;
        Ticket(yard.put)
    }

    /// Waits until this line has arrived. If nobody is driving, the one who asks drives himself,
    /// and takes along everything that lies there, also for the others.
    ///
    /// # Errors
    /// [`Broken`], if the disk could not store something, now or earlier.
    pub fn wait(&self, ticket: Ticket) -> Result<Receipt, Broken> {
        let mut yard = self.yard();
        loop {
            if ticket.0 <= yard.stored {
                return Ok(Receipt(()));
            }
            if yard.broken {
                return Err(Broken);
            }
            if yard.away {
                yard = self.back.wait(yard).expect(CALM);
                continue;
            }
            yard.away = true;
            yard.trips += 1;
            let load = std::mem::take(&mut yard.lines);
            let last = yard.put;
            drop(yard); // while the truck is away, others can put something here
            let there = (&self.file)
                .write_all(&load)
                .and_then(|()| self.file.sync_data());
            yard = self.yard();
            yard.away = false;
            match there {
                Ok(()) => yard.stored = last,
                Err(_) => yard.broken = true,
            }
            self.back.notify_all();
        }
    }

    /// How often has the truck driven?
    pub fn trips(&self) -> u64 {
        self.yard().trips
    }

    fn yard(&self) -> MutexGuard<'_, Yard> {
        self.yard.lock().expect(CALM)
    }
}

const CALM: &str = "nobody falls over while he holds the yard";

#[cfg(test)]
mod tests {
    use super::{Broken, Kept};
    use std::fs;
    use std::path::PathBuf;
    use std::thread;

    fn place(name: &str) -> PathBuf {
        let path = std::env::temp_dir().join(format!("kept-{}-{name}", std::process::id()));
        let _ = fs::remove_file(&path);
        path
    }

    #[test]
    fn a_receipt_means_that_it_stands_in_the_file() {
        let path = place("receipt");
        let (kept, before) = Kept::open(&path).unwrap();
        assert_eq!(before, "");
        let ticket = kept.put("bring 3 1 720");
        assert_eq!(fs::read_to_string(&path).unwrap(), ""); // only on the truck
        kept.wait(ticket).unwrap();
        assert_eq!(fs::read_to_string(&path).unwrap(), "bring 3 1 720\n");
    }

    #[test]
    fn many_people_share_the_truck_and_nothing_gets_lost() {
        let path = place("many");
        let (kept, _) = Kept::open(&path).unwrap();
        thread::scope(|s| {
            for person in 0..50 {
                let kept = &kept;
                s.spawn(move || {
                    for n in 0..20 {
                        let line = format!("{person} {n}");
                        kept.wait(kept.put(&line)).unwrap();
                        let file = fs::read_to_string(place_of("many")).unwrap();
                        assert!(file.lines().any(|l| l == line));
                    }
                });
            }
        });
        assert!(kept.trips() <= 1_000);
        let (_, after) = Kept::open(&path).unwrap();
        assert_eq!(after.lines().count(), 1_000);
    }

    fn place_of(name: &str) -> PathBuf {
        std::env::temp_dir().join(format!("kept-{}-{name}", std::process::id()))
    }

    #[test]
    fn half_a_line_is_cut_off() {
        let path = place("half");
        fs::write(&path, "found 3 7 10 black umbrella\nbring 3 1 7").unwrap();
        let (kept, before) = Kept::open(&path).unwrap();
        assert_eq!(before, "found 3 7 10 black umbrella\n");
        kept.wait(kept.put("bring 3 1 720")).unwrap();
        let after = fs::read_to_string(&path).unwrap();
        assert_eq!(after, "found 3 7 10 black umbrella\nbring 3 1 720\n");
    }

    #[test]
    fn if_the_disk_is_full_nobody_gets_a_receipt() {
        let (kept, _) = Kept::open_for_test("/dev/full");
        let (first, second) = (kept.put("one"), kept.put("two"));
        assert_eq!(kept.wait(first).unwrap_err(), Broken);
        assert_eq!(kept.wait(second).unwrap_err(), Broken);
        assert_eq!(kept.wait(kept.put("three")).unwrap_err(), Broken);
    }

    impl Kept {
        /// `/dev/full` says yes to everybody who opens it, and no to everybody who writes.
        fn open_for_test(path: &str) -> (Self, ()) {
            let file = fs::OpenOptions::new().write(true).open(path).unwrap();
            let kept = Self {
                file,
                yard: Default::default(),
                back: Default::default(),
            };
            (kept, ())
        }
    }
}

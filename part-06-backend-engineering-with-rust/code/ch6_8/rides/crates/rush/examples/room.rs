//! There is room for a few notes only. Who has to go, so that as few people as possible have to walk
//! to the shelf?
//!
//!     cargo run --release --example room STREAM.txt ...
//!
//! Every line of a stream is one question: the name of the page that somebody wants to see. The files
//! come from `trace.py` and `full.py`.

use notes::Room;
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet, VecDeque};
use std::error::Error;
use std::{env, fs, path::Path};

/// For every question: which page?
type Stream = Vec<u32>;

/// Answers whether the page was here. Afterwards, it is.
trait Way {
    fn ask(&mut self, page: u32) -> bool;
}

/// Whoever came first goes first.
struct FirstIn {
    most: usize,
    row: VecDeque<u32>,
    here: HashSet<u32>,
}

impl Way for FirstIn {
    fn ask(&mut self, page: u32) -> bool {
        if !self.here.insert(page) {
            return true;
        }
        self.row.push_back(page);
        if self.row.len() > self.most
            && let Some(gone) = self.row.pop_front()
        {
            self.here.remove(&gone);
        }
        false
    }
}

/// Whoever has not been asked for the longest time goes first.
struct LongestQuiet {
    most: usize,
    now: u64,
    last: HashMap<u32, u64>,
    row: BTreeMap<u64, u32>,
}

impl Way for LongestQuiet {
    fn ask(&mut self, page: u32) -> bool {
        self.now += 1;
        let before = self.last.insert(page, self.now);
        if let Some(before) = before {
            self.row.remove(&before);
        }
        self.row.insert(self.now, page);
        if self.row.len() > self.most
            && let Some((_, gone)) = self.row.pop_first()
        {
            self.last.remove(&gone);
        }
        before.is_some()
    }
}

/// The room from the crate `notes`.
struct WithAHand(Room<u32, ()>);

impl Way for WithAHand {
    fn ask(&mut self, page: u32) -> bool {
        let here = self.0.get(&page).is_some();
        if !here {
            self.0.keep(page, ());
        }
        here
    }
}

/// Knows the future. Whoever is needed last of all goes first. Nobody can be better than this.
struct Prophet {
    most: usize,
    now: usize,
    next: Vec<usize>, // for every question: when does somebody ask for the same page again?
    here: HashMap<u32, usize>,
    row: BTreeSet<(usize, u32)>,
}

impl Prophet {
    fn new(most: usize, stream: &[u32]) -> Self {
        let (mut next, mut seen) = (vec![usize::MAX; stream.len()], HashMap::new());
        for (now, &page) in stream.iter().enumerate().rev() {
            next[now] = seen.insert(page, now).unwrap_or(usize::MAX);
        }
        Self { most, now: 0, next, here: HashMap::new(), row: BTreeSet::new() }
    }
}

impl Way for Prophet {
    fn ask(&mut self, page: u32) -> bool {
        let next = self.next[self.now];
        self.now += 1;
        let before = self.here.insert(page, next);
        if let Some(before) = before {
            self.row.remove(&(before, page));
        }
        self.row.insert((next, page));
        if self.row.len() > self.most
            && let Some((_, gone)) = self.row.pop_last()
        {
            self.here.remove(&gone);
        }
        before.is_some()
    }
}

/// Of a hundred questions, so many do not find their note.
#[allow(clippy::cast_precision_loss)]
fn misses(way: &mut dyn Way, stream: &[u32]) -> f64 {
    let missed = stream.iter().filter(|&&page| !way.ask(page)).count();
    100.0 * missed as f64 / stream.len() as f64
}

fn read(file: &str) -> Result<Stream, Box<dyn Error>> {
    let (mut names, mut stream) = (HashMap::new(), vec![]);
    for name in fs::read_to_string(file)?.lines() {
        let new = u32::try_from(names.len())?;
        stream.push(*names.entry(name.to_owned()).or_insert(new));
    }
    Ok(stream)
}

fn main() -> Result<(), Box<dyn Error>> {
    for file in env::args().skip(1) {
        let stream = read(&file)?;
        let mut often: HashMap<u32, u32> = HashMap::new();
        for &page in &stream {
            *often.entry(page).or_default() += 1;
        }
        let once = often.values().filter(|&&times| times == 1).count();
        println!(
            "{}: {} questions for {} pages, {} of them only once",
            Path::new(&file).file_stem().unwrap_or_default().display(),
            stream.len(),
            often.len(),
            once
        );
        println!(
            "{:>12}{:>10}{:>14}{:>18}{:>12}{:>10}",
            "room for", "of 100", "first in", "longest quiet", "with a hand", "prophet"
        );
        for part in [0.1, 0.3, 1.0, 3.0, 10.0, 30.0] {
            #[allow(
                clippy::cast_possible_truncation,
                clippy::cast_sign_loss,
                clippy::cast_precision_loss
            )]
            let most = ((often.len() as f64 * part / 100.0) as usize).max(1);
            let mut ways: [Box<dyn Way>; 4] = [
                Box::new(FirstIn { most, row: VecDeque::new(), here: HashSet::new() }),
                Box::new(LongestQuiet { most, now: 0, last: HashMap::new(), row: BTreeMap::new() }),
                Box::new(WithAHand(Room::new(most))),
                Box::new(Prophet::new(most, &stream)),
            ];
            print!("{most:>12}{part:>10}");
            for (way, wide) in ways.iter_mut().zip([14, 18, 12, 10]) {
                print!("{:>wide$.1}", misses(way.as_mut(), &stream));
            }
            println!();
        }
        println!();
    }
    Ok(())
}

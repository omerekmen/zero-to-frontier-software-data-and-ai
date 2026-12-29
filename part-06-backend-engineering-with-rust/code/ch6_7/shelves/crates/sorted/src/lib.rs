//! Sorted runs. Everything that comes is sorted in memory first. When the room there is full, all of
//! it goes to the disk at once, from the beginning to the end, and nobody changes it any more. From
//! time to time, a few of these runs become one longer run.
//!
//! This is a log-structured merge tree, or an LSM tree. What a key and a value are, is up to the
//! caller. This one only knows which key comes before another.

mod filter;
mod run;

pub use filter::Filter;
use run::{Entries, Run, Writer};
use std::cell::Cell;
use std::collections::BTreeMap;
use std::fs::File;
use std::io::{self, BufWriter, Write};
use std::iter::Peekable;
use std::ops::Bound;
use std::path::PathBuf;

/// A key, and its value. Nothing instead of a value is a gravestone: from here on, there is none.
pub type Entry = (Vec<u8>, Option<Vec<u8>>);

/// How somebody wants to have it.
#[derive(Debug, Clone, Copy)]
pub struct Plan {
    /// So many bytes may wait in memory.
    pub room: usize,
    /// As soon as there are so many runs of the same size, they become one.
    pub runs: usize,
    /// So many bits of the filter for each entry. With 0, there is no filter.
    pub bits: f64,
}

impl Default for Plan {
    fn default() -> Self {
        Self { room: 1 << 20, runs: 4, bits: 10.0 }
    }
}

/// What it has cost until now.
#[derive(Debug, Default, Clone)]
pub struct Costs {
    /// Bytes for the log, so that nothing is lost if somebody pulls the plug.
    pub logged: u64,
    /// Bytes that went from memory to the disk.
    pub flushed: u64,
    /// Bytes that were already there, and were written once more.
    pub merged: u64,
    /// Blocks of the disk that somebody had to read for a question.
    pub blocks: Cell<u64>,
    /// So many of them were read for nothing.
    pub useless: Cell<u64>,
    /// Gravestones that somebody had to walk past.
    pub graves: Cell<u64>,
}

/// A shelf that is always sorted.
#[derive(Debug)]
pub struct Sorted {
    folder: PathBuf,
    plan: Plan,
    young: BTreeMap<Vec<u8>, Option<Vec<u8>>>,
    waiting: usize,
    log: BufWriter<File>,
    runs: Vec<Run>, // the oldest one first
    born: usize,
    costs: Costs,
}

impl Sorted {
    /// An empty shelf in an empty folder.
    pub fn new(folder: PathBuf, plan: Plan) -> io::Result<Self> {
        let log = BufWriter::new(File::create(folder.join("log"))?);
        let (young, runs, costs) = (BTreeMap::new(), Vec::new(), Costs::default());
        Ok(Self { folder, plan, young, waiting: 0, log, runs, born: 0, costs })
    }

    /// Puts a value here. Nobody looks whether there was one before.
    pub fn put(&mut self, key: &[u8], value: &[u8]) -> io::Result<()> {
        self.write(key, Some(value))
    }

    /// Takes it away. For this, something has to be written, too: a gravestone.
    pub fn remove(&mut self, key: &[u8]) -> io::Result<()> {
        self.write(key, None)
    }

    fn write(&mut self, key: &[u8], value: Option<&[u8]>) -> io::Result<()> {
        self.costs.logged += run::write(&mut self.log, key, value)?;
        self.waiting += key.len() + value.map_or(0, <[u8]>::len);
        self.young.insert(key.to_vec(), value.map(<[u8]>::to_vec));
        if self.waiting >= self.plan.room { self.flush() } else { Ok(()) }
    }

    /// Writes everything that waits in memory, in the right order, and then looks after the runs.
    pub fn flush(&mut self) -> io::Result<()> {
        if self.young.is_empty() {
            return Ok(());
        }
        let mut writer = self.writer(0)?;
        for (key, value) in std::mem::take(&mut self.young) {
            writer.push(&key, value.as_deref())?;
        }
        let run = writer.finish()?;
        self.costs.flushed += run.bytes;
        self.runs.push(run);
        self.log = BufWriter::new(File::create(self.folder.join("log"))?);
        self.waiting = 0;
        while let Some(same) = self.runs.len().checked_sub(self.plan.runs)
            && self.runs[same..].iter().all(|run| run.level == self.runs[same].level)
        {
            self.merge(same)?;
        }
        Ok(())
    }

    /// Makes one run out of all the runs from here on.
    fn merge(&mut self, first: usize) -> io::Result<()> {
        let old = self.runs.split_off(first);
        let mut writer = self.writer(old[0].level + 1)?;
        let sources = old.iter().rev().map(|run| run.entries(None, &self.costs)).collect();
        for entry in Merge::of(sources) {
            let (key, value) = entry?;
            // Below the oldest run there is nothing that a gravestone could hide.
            if value.is_some() || first > 0 {
                writer.push(&key, value.as_deref())?;
            }
        }
        let run = writer.finish()?;
        self.costs.merged += run.bytes;
        self.runs.push(run);
        old.into_iter().try_for_each(Run::throw_away)
    }

    /// Makes one run out of everything. This is also the end of all gravestones.
    pub fn tidy_up(&mut self) -> io::Result<()> {
        self.flush()?;
        if self.runs.is_empty() { Ok(()) } else { self.merge(0) }
    }

    /// What stands here? The youngest one who knows something is right.
    pub fn get(&self, key: &[u8]) -> io::Result<Option<Vec<u8>>> {
        if let Some(value) = self.young.get(key) {
            return Ok(value.clone());
        }
        for run in self.runs.iter().rev() {
            if run.filter.perhaps(key)
                && let Some(value) = run.get(key, &self.costs)?
            {
                return Ok(value);
            }
        }
        Ok(None)
    }

    /// Everything from this key on, in the right order, until the caller has enough.
    pub fn from<'a>(
        &'a self,
        key: &[u8],
    ) -> impl Iterator<Item = io::Result<(Vec<u8>, Vec<u8>)>> + 'a {
        let young = self.young.range::<[u8], _>((Bound::Included(key), Bound::Unbounded));
        let young = young.map(|(key, value)| Ok((key.clone(), value.clone())));
        let mut sources: Vec<Entries<'a>> = vec![Box::new(young)];
        sources.extend(self.runs.iter().rev().map(|run| run.entries(Some(key), &self.costs)));
        Merge::of(sources).filter_map(|entry| match entry {
            Ok((key, Some(value))) => Some(Ok((key, value))),
            Ok((_, None)) => {
                self.costs.graves.update(|graves| graves + 1);
                None
            }
            Err(why) => Some(Err(why)),
        })
    }

    /// What has it cost until now?
    #[must_use]
    pub const fn costs(&self) -> &Costs {
        &self.costs
    }

    /// How many entries are in each run? The oldest one comes first.
    #[must_use]
    pub fn runs(&self) -> Vec<usize> {
        self.runs.iter().map(|run| run.entries).collect()
    }

    /// How much room does it need on the disk?
    #[must_use]
    pub fn bytes(&self) -> u64 {
        self.runs.iter().map(|run| run.bytes).sum()
    }

    /// Gives every run a new filter, with so many bits for each of its entries.
    pub fn filters(&mut self, bits: impl Fn(usize) -> f64) -> io::Result<()> {
        for run in &mut self.runs {
            run.renew_filter(bits(run.entries))?;
        }
        Ok(())
    }

    fn writer(&mut self, level: usize) -> io::Result<Writer> {
        self.born += 1;
        Writer::new(self.folder.join(format!("run-{:05}", self.born)), level, self.plan.bits)
    }
}

impl Drop for Sorted {
    fn drop(&mut self) {
        let _ = self.log.flush();
    }
}

/// Several sorted sources become one. If two of them know the same key, the first source is right.
struct Merge<'a> {
    sources: Vec<Peekable<Entries<'a>>>,
}

impl<'a> Merge<'a> {
    fn of(sources: Vec<Entries<'a>>) -> Self {
        Self { sources: sources.into_iter().map(Iterator::peekable).collect() }
    }
}

impl Iterator for Merge<'_> {
    type Item = io::Result<Entry>;

    fn next(&mut self) -> Option<Self::Item> {
        let mut first: Option<(usize, Vec<u8>)> = None;
        for (n, source) in self.sources.iter_mut().enumerate() {
            match source.peek() {
                Some(Ok((key, _))) if first.as_ref().is_none_or(|(_, least)| key < least) => {
                    first = Some((n, key.clone()));
                }
                Some(Err(_)) => return source.next(),
                _ => {}
            }
        }
        let (n, key) = first?;
        for older in &mut self.sources[n + 1..] {
            older.next_if(|entry| matches!(entry, Ok((same, _)) if *same == key));
        }
        self.sources[n].next()
    }
}

#[cfg(test)]
mod tests;

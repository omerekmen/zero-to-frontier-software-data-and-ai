//! One run on the disk. It is written once, from the beginning to the end.

use crate::{Costs, Entry, Filter};
use std::fs::{self, File};
use std::io::{self, BufWriter, Write};
use std::os::unix::fs::FileExt;
use std::path::PathBuf;

/// So many bytes are read at once.
const BLOCK: usize = 4_096;
/// Instead of the length of a value: this is a gravestone.
const GONE: u32 = u32::MAX;

pub type Entries<'a> = Box<dyn Iterator<Item = io::Result<Entry>> + 'a>;

/// A sorted file. Its filter and the first key of every block are in memory.
#[derive(Debug)]
pub struct Run {
    path: PathBuf,
    file: File,
    blocks: Vec<(Vec<u8>, u64)>,
    pub filter: Filter,
    pub level: usize,
    pub entries: usize,
    pub bytes: u64,
}

impl Run {
    /// Looks for one key. The outer `Option` says whether this run knows anything about it.
    pub fn get(&self, key: &[u8], costs: &Costs) -> io::Result<Option<Option<Vec<u8>>>> {
        let after = self.blocks.partition_point(|(first, _)| first.as_slice() <= key);
        if let Some(block) = after.checked_sub(1) {
            costs.blocks.update(|blocks| blocks + 1);
            for (found, value) in self.block(block)? {
                if found == key {
                    return Ok(Some(value));
                }
            }
            costs.useless.update(|useless| useless + 1);
        }
        Ok(None)
    }

    /// Everything, or everything from this key on.
    pub fn entries<'a>(&'a self, from: Option<&[u8]>, costs: &'a Costs) -> Entries<'a> {
        let from = from.unwrap_or_default().to_vec();
        let after = self.blocks.partition_point(|(first, _)| *first <= from);
        let blocks = after.saturating_sub(1)..self.blocks.len();
        let entries = blocks.flat_map(move |block| {
            costs.blocks.update(|blocks| blocks + 1);
            match self.block(block) {
                Ok(entries) => entries.into_iter().map(Ok).collect(),
                Err(why) => vec![Err(why)],
            }
        });
        Box::new(entries.skip_while(move |entry| matches!(entry, Ok((key, _)) if *key < from)))
    }

    /// Reads one block, and takes it apart.
    fn block(&self, block: usize) -> io::Result<Vec<Entry>> {
        let from = self.blocks[block].1;
        let until = self.blocks.get(block + 1).map_or(self.bytes, |(_, next)| *next);
        let mut bytes = vec![0; (until - from) as usize];
        self.file.read_exact_at(&mut bytes, from)?;
        let (mut rest, mut entries) = (bytes.as_slice(), Vec::new());
        while let Some((head, after)) = rest.split_first_chunk::<8>() {
            let key = u32::from_le_bytes([head[0], head[1], head[2], head[3]]) as usize;
            let long = u32::from_le_bytes([head[4], head[5], head[6], head[7]]);
            let (key, after) = after.split_at(key);
            let (value, after) = after.split_at(if long == GONE { 0 } else { long as usize });
            entries.push((key.to_vec(), (long != GONE).then(|| value.to_vec())));
            rest = after;
        }
        Ok(entries)
    }

    /// Makes another filter out of the keys.
    pub fn renew_filter(&mut self, bits: f64) -> io::Result<()> {
        let (costs, mut filter) = (Costs::default(), Filter::new(self.entries, bits));
        for entry in self.entries(None, &costs) {
            filter.add(&entry?.0);
        }
        self.filter = filter;
        Ok(())
    }

    /// Nobody needs it any more.
    pub fn throw_away(self) -> io::Result<()> {
        fs::remove_file(self.path)
    }
}

/// Writes one entry, and says how long it was.
pub fn write(to: &mut impl Write, key: &[u8], value: Option<&[u8]>) -> io::Result<u64> {
    to.write_all(&(key.len() as u32).to_le_bytes())?;
    to.write_all(&value.map_or(GONE, |value| value.len() as u32).to_le_bytes())?;
    to.write_all(key)?;
    to.write_all(value.unwrap_or_default())?;
    Ok((8 + key.len() + value.map_or(0, <[u8]>::len)) as u64)
}

/// Somebody who writes a run. The keys have to come in the right order.
pub struct Writer {
    path: PathBuf,
    file: BufWriter<File>,
    blocks: Vec<(Vec<u8>, u64)>,
    keys: Vec<Vec<u8>>,
    level: usize,
    bits: f64,
    bytes: u64,
}

impl Writer {
    pub fn new(path: PathBuf, level: usize, bits: f64) -> io::Result<Self> {
        let file = BufWriter::with_capacity(1 << 18, File::create_new(&path)?);
        Ok(Self { path, file, blocks: Vec::new(), keys: Vec::new(), level, bits, bytes: 0 })
    }

    pub fn push(&mut self, key: &[u8], value: Option<&[u8]>) -> io::Result<()> {
        if self.blocks.last().is_none_or(|(_, begin)| self.bytes - begin >= BLOCK as u64) {
            self.blocks.push((key.to_vec(), self.bytes));
        }
        self.bytes += write(&mut self.file, key, value)?;
        self.keys.push(key.to_vec());
        Ok(())
    }

    pub fn finish(self) -> io::Result<Run> {
        self.file.into_inner().map_err(io::IntoInnerError::into_error)?;
        let mut filter = Filter::new(self.keys.len(), self.bits);
        self.keys.iter().for_each(|key| filter.add(key));
        let (file, entries) = (File::open(&self.path)?, self.keys.len());
        let Self { path, blocks, level, bytes, .. } = self;
        Ok(Run { path, file, blocks, filter, level, entries, bytes })
    }
}

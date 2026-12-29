//! A cloakroom. Whoever brings a coat gets a number, and whoever brings the number gets the coat.
//! Nobody here knows what is in the pockets.
//!
//! Everything that comes in is written at the end of one long book, and a map in memory knows the
//! places. Nothing in the book is ever changed. This is how Bitcask works, the oldest store of Riak.

use std::collections::HashMap;
use std::fs::{self, File, OpenOptions};
use std::io::{self, BufReader, Read};
use std::os::unix::fs::FileExt;
use std::path::{Path, PathBuf};

/// For everything that has no last moment.
pub const FOR_EVER: u64 = u64::MAX;

/// In front of every entry: is it whole, until when is it good, and how long are key and value?
const HEAD: usize = 20;
/// Instead of the length of a value: from here on, there is none.
const GONE: u32 = u32::MAX;

/// The next entry of the book: its key, how long its value is, and until when it is good.
type Found = (Box<[u8]>, u32, u64);

/// Where does it hang?
#[derive(Debug, Clone, Copy)]
struct Place {
    at: u64,
    long: u32,
    until: u64,
}

/// One long book on the disk, and in memory the place of every key.
#[derive(Debug)]
pub struct Keys {
    path: PathBuf,
    book: File,
    end: u64,
    places: HashMap<Box<[u8]>, Place>,
}

impl Keys {
    /// Opens a cloakroom, or makes a new one. For this, the whole book has to be read once.
    pub fn open(path: &Path) -> io::Result<Self> {
        let book =
            OpenOptions::new().read(true).write(true).create(true).truncate(false).open(path)?;
        let mut keys = Self { path: path.to_owned(), book, end: 0, places: HashMap::new() };
        let mut reader = BufReader::with_capacity(1 << 20, keys.book.try_clone()?);
        while let Some((key, long, until)) = next(&mut reader)? {
            let value = keys.end + (HEAD + key.len()) as u64;
            if long == GONE {
                keys.places.remove(&key);
                keys.end = value;
            } else {
                keys.end = value + u64::from(long);
                keys.places.insert(key, Place { at: value, long, until });
            }
        }
        keys.book.set_len(keys.end)?; // whatever is not whole was never promised to anybody
        Ok(keys)
    }

    /// Hangs something up. If there was something under this key, only the new one counts from now on.
    pub fn put(&mut self, key: &[u8], value: &[u8], until: u64) -> io::Result<()> {
        let place =
            Place { at: self.end + (HEAD + key.len()) as u64, long: value.len() as u32, until };
        self.write(&entry(key, Some(value), until))?;
        self.places.insert(key.into(), place);
        Ok(())
    }

    /// What hangs there? One look into the map, and one look into the book.
    pub fn get(&self, key: &[u8], now: u64) -> io::Result<Option<Vec<u8>>> {
        let Some(place) = self.places.get(key).filter(|place| now < place.until) else {
            return Ok(None);
        };
        let mut value = vec![0; place.long as usize];
        self.book.read_exact_at(&mut value, place.at)?;
        Ok(Some(value))
    }

    /// Hands it over, and then the number is worth nothing any more.
    pub fn take(&mut self, key: &[u8], now: u64) -> io::Result<Option<Vec<u8>>> {
        let value = self.get(key, now)?;
        if self.places.remove(key).is_some() {
            self.write(&entry(key, None, 0))?;
        }
        Ok(value)
    }

    /// Copies everything that still counts into a new book, and throws the old one away.
    pub fn tidy_up(&mut self, now: u64) -> io::Result<()> {
        let path = self.path.with_extension("new");
        let _ = fs::remove_file(&path);
        let mut new = Self::open(&path)?;
        for (key, place) in self.places.iter().filter(|(_, place)| now < place.until) {
            let value = self.get(key, now)?.unwrap_or_default();
            new.put(key, &value, place.until)?;
        }
        new.book.sync_all()?;
        fs::rename(&path, &self.path)?;
        *self = Self { path: self.path.clone(), ..new };
        Ok(())
    }

    /// Waits until everything is really on the disk.
    pub fn sync(&self) -> io::Result<()> {
        self.book.sync_data()
    }

    /// How many numbers have been handed out? Some of them may be too old already.
    #[must_use]
    pub fn len(&self) -> usize {
        self.places.len()
    }

    /// Is nothing here?
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.places.is_empty()
    }

    /// How long is the book?
    #[must_use]
    pub fn bytes(&self) -> u64 {
        self.end
    }

    fn write(&mut self, entry: &[u8]) -> io::Result<()> {
        self.book.write_all_at(entry, self.end)?;
        self.end += entry.len() as u64;
        Ok(())
    }
}

/// How an entry looks in the book.
fn entry(key: &[u8], value: Option<&[u8]>, until: u64) -> Vec<u8> {
    let long = value.map_or(GONE, |value| value.len() as u32);
    let mut bytes = vec![0; 4];
    bytes.extend(until.to_le_bytes());
    bytes.extend((key.len() as u32).to_le_bytes());
    bytes.extend(long.to_le_bytes());
    bytes.extend(key);
    bytes.extend(value.unwrap_or_default());
    let sum = checksum(&bytes[4..]);
    bytes[..4].copy_from_slice(&sum.to_le_bytes());
    bytes
}

/// Reads the next entry. If it is not whole, somebody has pulled the plug, and the book ends here.
fn next(book: &mut impl Read) -> io::Result<Option<Found>> {
    let mut head = [0; HEAD];
    if read(book, &mut head)? < HEAD {
        return Ok(None);
    }
    let number =
        |at: usize| u32::from_le_bytes([head[at], head[at + 1], head[at + 2], head[at + 3]]);
    let until = u64::from(number(4)) | u64::from(number(8)) << 32;
    let (key, long) = (number(12) as usize, number(16));
    let rest = key + if long == GONE { 0 } else { long as usize };
    let mut bytes = head[4..].to_vec();
    let arrived = book.take(rest as u64).read_to_end(&mut bytes)?;
    if arrived < rest || checksum(&bytes) != number(0) {
        return Ok(None);
    }
    Ok(Some((bytes[HEAD - 4..HEAD - 4 + key].into(), long, until)))
}

/// Fills as much as there is.
fn read(book: &mut impl Read, bytes: &mut [u8]) -> io::Result<usize> {
    let mut at = 0;
    while at < bytes.len() {
        match book.read(&mut bytes[at..])? {
            0 => break,
            n => at += n,
        }
    }
    Ok(at)
}

/// A number that is another one as soon as a single sign is another one (FNV-1a).
fn checksum(bytes: &[u8]) -> u32 {
    bytes.iter().fold(0x811C_9DC5, |sum, byte| (sum ^ u32::from(*byte)).wrapping_mul(0x0100_0193))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeMap;

    /// A file with a name of its own, which is gone after the test.
    struct Paper(PathBuf);
    impl Paper {
        fn new(name: &str) -> Self {
            let path = std::env::temp_dir().join(format!("keys-{}-{name}", std::process::id()));
            let _ = fs::remove_file(&path);
            Self(path)
        }
    }
    impl Drop for Paper {
        fn drop(&mut self) {
            let _ = fs::remove_file(&self.0);
        }
    }

    #[test]
    fn a_code_opens_the_door_only_once_and_not_too_late() {
        let paper = Paper::new("once");
        let mut keys = Keys::open(&paper.0).unwrap();
        keys.put(b"code:4711", b"guest 17", 300).unwrap();
        assert_eq!(keys.get(b"code:4711", 299).unwrap(), Some(b"guest 17".to_vec()));
        assert_eq!(keys.get(b"code:4711", 300).unwrap(), None);
        assert_eq!(keys.take(b"code:4711", 5).unwrap(), Some(b"guest 17".to_vec()));
        assert_eq!(keys.take(b"code:4711", 5).unwrap(), None);
        assert_eq!(Keys::open(&paper.0).unwrap().get(b"code:4711", 5).unwrap(), None);
    }

    #[test]
    fn wherever_the_plug_is_pulled_everything_before_it_is_there() {
        let paper = Paper::new("plug");
        let mut keys = Keys::open(&paper.0).unwrap();
        let mut ends = vec![0];
        for n in 0..5u8 {
            keys.put(&[n], &vec![n; usize::from(n) * 3], FOR_EVER).unwrap();
            ends.push(keys.bytes());
        }
        let whole = fs::read(&paper.0).unwrap();
        for cut in 0..=whole.len() {
            fs::write(&paper.0, &whole[..cut]).unwrap();
            let keys = Keys::open(&paper.0).unwrap();
            let complete = ends.iter().filter(|end| **end as usize <= cut).count() - 1;
            assert_eq!(keys.len(), complete, "after {cut} bytes");
        }
    }

    #[test]
    fn it_answers_like_a_map_also_after_tidying_up_and_opening_again() {
        let paper = Paper::new("map");
        let (mut keys, mut map) = (Keys::open(&paper.0).unwrap(), BTreeMap::new());
        let mut dice = 1u64;
        for step in 0..20_000 {
            dice = dice
                .wrapping_mul(6_364_136_223_846_793_005)
                .wrapping_add(1_442_695_040_888_963_407);
            let (key, choice) = ((dice >> 40) as u8, (dice >> 50) % 8);
            if choice < 5 {
                keys.put(&[key], &dice.to_le_bytes(), FOR_EVER).unwrap();
                map.insert(key, dice.to_le_bytes().to_vec());
            } else {
                assert_eq!(keys.take(&[key], 0).unwrap(), map.remove(&key));
            }
            if step % 5_000 == 0 {
                keys.tidy_up(0).unwrap();
                keys = Keys::open(&paper.0).unwrap();
            }
        }
        assert_eq!(keys.len(), map.len());
        for (key, value) in map {
            assert_eq!(keys.get(&[key], 0).unwrap(), Some(value));
        }
    }
}

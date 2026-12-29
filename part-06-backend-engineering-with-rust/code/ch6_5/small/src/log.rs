//! What if it stops exactly here? First, everything is written into a log. Then the disk has to
//! say that it is there. And only then, somebody is told.

use crate::versions::Transaction;
use std::collections::{BTreeMap, BTreeSet};

/// A disk, as it really is. What we have written is only floating, until we ask for a sync.
#[derive(Debug, Default, Clone)]
pub struct Disk {
    kept: Vec<u8>,
    floating: Vec<u8>,
}

impl Disk {
    /// Writes something at the end. Nobody has promised yet that it will be there tomorrow.
    pub fn write(&mut self, bytes: &[u8]) {
        self.floating.extend(bytes);
    }

    /// Waits until everything is really there.
    pub fn sync(&mut self) {
        self.kept.append(&mut self.floating);
    }

    /// How many bytes are still floating?
    #[must_use]
    pub fn floating(&self) -> usize {
        self.floating.len()
    }

    /// The power is gone. So many of the floating bytes have arrived, and the rest has not. Some
    /// disks have already made room for it, and then there are zeros.
    #[must_use]
    pub fn after_a_cut(&self, arrived: usize, zeros: bool) -> Vec<u8> {
        let mut bytes = [&self.kept, &self.floating[..arrived]].concat();
        if zeros {
            bytes.resize(self.kept.len() + self.floating.len(), 0);
        }
        bytes
    }
}

/// One line of the log.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Line {
    /// This transaction has given a new value to a row.
    Change(Transaction, u32, i64),
    /// This transaction is complete.
    Commit(Transaction),
}

impl Line {
    /// How long is it, is it whole, and then the line itself.
    #[must_use]
    pub fn to_bytes(self) -> Vec<u8> {
        let body = match self {
            Self::Change(who, name, value) => {
                [&who.to_le_bytes()[..], &name.to_le_bytes(), &value.to_le_bytes()].concat()
            }
            Self::Commit(who) => who.to_le_bytes().to_vec(),
        };
        [&(body.len() as u32).to_le_bytes()[..], &checksum(&body).to_le_bytes(), &body].concat()
    }

    /// Reads one line, and gives back the rest. If it is not whole, there is nothing.
    #[must_use]
    pub fn read(bytes: &[u8], trusting: bool) -> Option<(Self, &[u8])> {
        let (length, rest) = bytes.split_first_chunk()?;
        let (sum, rest) = rest.split_first_chunk()?;
        let (body, rest) = rest.split_at_checked(u32::from_le_bytes(*length) as usize)?;
        if !trusting && checksum(body) != u32::from_le_bytes(*sum) {
            return None;
        }
        let (who, body) = body.split_first_chunk()?;
        let who = u32::from_le_bytes(*who);
        let line = match body.split_first_chunk() {
            None => Self::Commit(who),
            Some((name, value)) => {
                let value = i64::from_le_bytes(value.try_into().ok()?);
                Self::Change(who, u32::from_le_bytes(*name), value)
            }
        };
        Some((line, rest))
    }
}

/// The checksum that PostgreSQL uses for its log, too. It is called CRC-32C.
#[must_use]
pub fn checksum(bytes: &[u8]) -> u32 {
    let mut sum = u32::MAX;
    for &byte in bytes {
        sum ^= u32::from(byte);
        for _ in 0..8 {
            sum = if sum & 1 == 1 { (sum >> 1) ^ 0x82F6_3B78 } else { sum >> 1 };
        }
    }
    !sum
}

/// What we do when the house is opened again.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Morning {
    /// We read until a line is broken, and take what has reached its end.
    Careful,
    /// We take every change, also if the transaction has never reached its end.
    TakesEverything,
    /// We do not look at the checksums.
    Trusting,
}

/// Reads the whole log, and makes the rows from it.
#[must_use]
pub fn open(mut bytes: &[u8], morning: Morning) -> BTreeMap<u32, i64> {
    let mut lines = vec![];
    while let Some((line, rest)) = Line::read(bytes, morning == Morning::Trusting) {
        lines.push(line);
        bytes = rest;
    }
    let complete: BTreeSet<Transaction> = lines
        .iter()
        .filter_map(|line| if let Line::Commit(who) = line { Some(*who) } else { None })
        .collect();
    let mut rows = BTreeMap::new();
    for line in lines {
        if let Line::Change(who, name, value) = line
            && (complete.contains(&who) || morning == Morning::TakesEverything)
        {
            rows.insert(name, value);
        }
    }
    rows
}

#[cfg(test)]
mod tests {
    use super::{Disk, Line, Morning, checksum, open};

    #[test]
    fn the_checksum_is_the_one_of_everybody_else() {
        assert_eq!(checksum(b"123456789"), 0xE306_9283); // from RFC 3720 and many tables
    }

    #[test]
    fn a_line_comes_back_as_it_was() {
        for line in [Line::Change(3, 17, -30), Line::Commit(3)] {
            assert_eq!(Line::read(&line.to_bytes(), false), Some((line, &[][..])));
        }
    }

    #[test]
    fn a_broken_line_is_no_line() {
        let whole = Line::Change(3, 17, -30).to_bytes();
        for at in 0..whole.len() {
            assert_eq!(Line::read(&whole[..at], false), None, "only {at} bytes have arrived");
            let mut other = whole.clone();
            other[at] ^= 1;
            assert_eq!(Line::read(&other, false), None, "byte {at} is not right");
        }
    }

    #[test]
    fn only_what_is_complete_has_happened() {
        let mut disk = Disk::default();
        for line in [Line::Change(1, 7, 70), Line::Change(2, 8, 80), Line::Commit(2)] {
            disk.write(&line.to_bytes());
        }
        let bytes = disk.after_a_cut(disk.floating(), false);
        assert_eq!(open(&bytes, Morning::Careful).into_iter().collect::<Vec<_>>(), [(8, 80)]);
    }
}

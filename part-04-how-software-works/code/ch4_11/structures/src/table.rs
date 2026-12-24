//! A hash table like those of Rust and Go. Eight hooks form a group, and on each hook there is
//! a label of one byte. It says whether the hook is empty, or what probably hangs there.

use std::borrow::Borrow;
use std::hash::{BuildHasher, Hash, RandomState};
use std::{iter, mem};

const EMPTY: u8 = 0b1111_1111;
const GONE: u8 = 0b1000_0000; // something hung here once, so the search must go on
const ONES: u64 = 0x0101_0101_0101_0101;
const TOPS: u64 = 0x8080_8080_8080_8080;

struct Group<K, V> {
    labels: [u8; 8],
    hooks: [Option<(K, V)>; 8],
}

/// Compares eight labels in one step. A hook may be named by mistake, but none is forgotten.
fn similar(labels: [u8; 8], label: u8) -> impl Iterator<Item = usize> {
    let differences = u64::from_le_bytes(labels) ^ (ONES * u64::from(label));
    let mut found = differences.wrapping_sub(ONES) & !differences & TOPS;
    iter::from_fn(move || {
        let place = found.trailing_zeros() / 8;
        found &= found.wrapping_sub(1); // removes the lowest one
        (place < 8).then_some(place as usize)
    })
}

fn has_empty(labels: [u8; 8]) -> bool {
    let labels = u64::from_le_bytes(labels);
    labels & (labels << 1) & TOPS != 0
}

pub struct Table<K, V, S = RandomState> {
    groups: Vec<Group<K, V>>, // their number is a power of two, or zero
    len: usize,
    free: usize, // so many empty hooks may still be used
    state: S,
}

impl<K, V> Default for Table<K, V> {
    fn default() -> Self {
        Self::with_state(RandomState::new())
    }
}

impl<K, V, S> Table<K, V, S> {
    pub fn with_state(state: S) -> Self {
        Self { groups: Vec::new(), len: 0, free: 0, state }
    }

    pub fn len(&self) -> usize {
        self.len
    }

    pub fn is_empty(&self) -> bool {
        self.len == 0
    }

    /// In no special order.
    pub fn iter(&self) -> impl Iterator<Item = (&K, &V)> {
        self.groups.iter().flat_map(|group| &group.hooks).flatten().map(|(key, value)| (key, value))
    }

    /// The groups that belong to this number, from the first one to the last.
    fn way(&self, hash: u64) -> impl Iterator<Item = usize> + use<K, V, S> {
        let number = self.groups.len();
        (0..number).scan(hash as usize, move |place, step| {
            *place = place.wrapping_add(step);
            Some(*place & (number - 1))
        })
    }

    fn find<Q>(&self, hash: u64, key: &Q) -> Option<(usize, usize)>
    where
        K: Borrow<Q>,
        Q: Eq + ?Sized,
    {
        for group in self.way(hash) {
            let Group { labels, hooks } = &self.groups[group];
            for place in similar(*labels, label(hash)) {
                if hooks[place].as_ref().is_some_and(|(other, _)| other.borrow() == key) {
                    return Some((group, place));
                }
            }
            if has_empty(*labels) {
                break; // otherwise it would hang here
            }
        }
        None
    }

    /// Hangs up something new. There must be a free hook.
    fn hang(&mut self, hash: u64, key: K, value: V) {
        for group in self.way(hash) {
            let Group { labels, hooks } = &mut self.groups[group];
            if let Some(place) = labels.iter().position(|label| *label >= GONE) {
                self.free -= usize::from(labels[place] == EMPTY);
                labels[place] = label(hash);
                hooks[place] = Some((key, value));
                return;
            }
        }
        unreachable!("one of eight hooks is always free");
    }
}

/// The upper seven bits. The lower ones have already chosen the group.
fn label(hash: u64) -> u8 {
    (hash >> 57) as u8
}

impl<K: Hash + Eq, V, S: BuildHasher> Table<K, V, S> {
    pub fn get<Q>(&self, key: &Q) -> Option<&V>
    where
        K: Borrow<Q>,
        Q: Hash + Eq + ?Sized,
    {
        let (group, place) = self.find(self.state.hash_one(key), key)?;
        self.groups[group].hooks[place].as_ref().map(|(_, value)| value)
    }

    pub fn insert(&mut self, key: K, value: V) -> Option<V> {
        let hash = self.state.hash_one(&key);
        if let Some((group, place)) = self.find(hash, &key) {
            let old = self.groups[group].hooks[place].replace((key, value));
            return old.map(|(_, value)| value);
        }
        if self.free == 0 {
            self.move_house();
        }
        self.hang(hash, key, value);
        self.len += 1;
        None
    }

    pub fn remove<Q>(&mut self, key: &Q) -> Option<V>
    where
        K: Borrow<Q>,
        Q: Hash + Eq + ?Sized,
    {
        let (group, place) = self.find(self.state.hash_one(key), key)?;
        let Group { labels, hooks } = &mut self.groups[group];
        // As long as a hook of this group is empty, nobody has ever had to go past it.
        let unknown = has_empty(*labels);
        labels[place] = if unknown { EMPTY } else { GONE };
        self.free += usize::from(unknown);
        self.len -= 1;
        hooks[place].take().map(|(_, value)| value)
    }

    /// Everything moves into a new table, usually of twice the size.
    fn move_house(&mut self) {
        let number = (self.len / 4 + 1).next_power_of_two();
        let new = || Group { labels: [EMPTY; 8], hooks: [const { None }; 8] };
        let old = mem::replace(&mut self.groups, iter::repeat_with(new).take(number).collect());
        self.free = 7 * number; // one of eight stays empty, so that every search ends
        for (key, value) in old.into_iter().flat_map(|group| group.hooks).flatten() {
            self.hang(self.state.hash_one(&key), key, value);
        }
    }
}

//! A room for so many notes, and not one more. Who has to go when a new one comes?
//!
//! This is SIEVE, by Yazhuo Zhang and others (2024). All notes stand in a row, the newest one in
//! front. Whoever is asked for something gets a mark, and stays where he is. If somebody has to go,
//! a hand walks from the oldest one to the front. It takes the mark away from everybody who has
//! one, and the first one without a mark goes home. The next time, the hand goes on from there.

use std::borrow::Borrow;
use std::collections::HashMap;
use std::hash::Hash;
use std::mem;

/// There is nobody at this place.
const NOBODY: usize = usize::MAX;

#[derive(Debug)]
struct Note<K, V> {
    key: K,
    answer: V,
    asked: bool,
    newer: usize, // his neighbours in the row
    older: usize,
}

/// Room for so many notes.
#[derive(Debug)]
pub struct Room<K, V> {
    most: usize,
    places: HashMap<K, usize>,
    notes: Vec<Note<K, V>>,
    newest: usize,
    oldest: usize,
    hand: usize,
}

impl<K: Clone + Eq + Hash, V> Room<K, V> {
    /// An empty room for at least one note.
    #[must_use]
    pub fn new(most: usize) -> Self {
        let (places, notes) = (HashMap::new(), vec![]);
        Self { most: most.max(1), places, notes, newest: NOBODY, oldest: NOBODY, hand: NOBODY }
    }

    /// So many notes are here.
    #[must_use]
    pub fn len(&self) -> usize {
        self.notes.len()
    }

    /// Is nobody here?
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.notes.is_empty()
    }

    /// What stands on this note? Whoever is asked gets a mark. Nothing else moves.
    pub fn get<Q: Eq + Hash + ?Sized>(&mut self, key: &Q) -> Option<&V>
    where
        K: Borrow<Q>,
    {
        let note = &mut self.notes[*self.places.get(key)?];
        note.asked = true;
        Some(&note.answer)
    }

    /// Keeps a note. If the room is full, somebody else goes home, and we hear who it was.
    pub fn keep(&mut self, key: K, answer: V) -> Option<(K, V)> {
        if let Some(&place) = self.places.get(&key) {
            return Some((key, mem::replace(&mut self.notes[place].answer, answer)));
        }
        let gone = (self.notes.len() == self.most).then(|| self.send_one_home());
        let place = self.notes.len();
        self.notes.push(Note {
            key: key.clone(),
            answer,
            asked: false,
            newer: NOBODY,
            older: self.newest,
        });
        self.join(self.newest, place);
        self.newest = place;
        if self.oldest == NOBODY {
            self.oldest = place;
        }
        self.places.insert(key, place);
        gone
    }

    /// Wipes one note.
    pub fn wipe<Q: Eq + Hash + ?Sized>(&mut self, key: &Q) -> Option<V>
    where
        K: Borrow<Q>,
    {
        let place = *self.places.get(key)?;
        Some(self.take(place).1)
    }

    /// Wipes every note for which somebody says yes.
    pub fn wipe_where(&mut self, mut which: impl FnMut(&K, &V) -> bool) {
        let gone: Vec<K> = self
            .notes
            .iter()
            .filter(|note| which(&note.key, &note.answer))
            .map(|note| note.key.clone())
            .collect();
        for key in gone {
            self.wipe(&key);
        }
    }

    fn send_one_home(&mut self) -> (K, V) {
        let mut place = if self.hand == NOBODY { self.oldest } else { self.hand };
        while mem::take(&mut self.notes[place].asked) {
            place = self.notes[place].newer;
            if place == NOBODY {
                place = self.oldest; // the hand has seen everybody, and begins again
            }
        }
        self.hand = place;
        self.take(place)
    }

    /// Takes a note out of the row. The last one in the memory moves into its place.
    fn take(&mut self, place: usize) -> (K, V) {
        let (newer, older) = (self.notes[place].newer, self.notes[place].older);
        if self.hand == place {
            self.hand = newer;
        }
        if self.newest == place {
            self.newest = older;
        }
        if self.oldest == place {
            self.oldest = newer;
        }
        self.join(older, newer);
        let Note { key, answer, .. } = self.notes.swap_remove(place);
        self.places.remove(&key);
        let last = self.notes.len();
        if place < last {
            self.has_moved(last, place);
        }
        (key, answer)
    }

    /// Whoever stood at `from` stands at `to` now, and everybody who knows him has to hear it.
    fn has_moved(&mut self, from: usize, to: usize) {
        let (newer, older) = (self.notes[to].newer, self.notes[to].older);
        self.join(older, to);
        self.join(to, newer);
        for end in [&mut self.newest, &mut self.oldest, &mut self.hand] {
            if *end == from {
                *end = to;
            }
        }
        self.places.insert(self.notes[to].key.clone(), to);
    }

    /// These two are neighbours now.
    fn join(&mut self, older: usize, newer: usize) {
        if let Some(note) = self.notes.get_mut(older) {
            note.newer = newer;
        }
        if let Some(note) = self.notes.get_mut(newer) {
            note.older = older;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::Room;
    use std::collections::VecDeque;

    fn here(room: &Room<char, ()>) -> String {
        let (mut row, mut place) = (String::new(), room.newest);
        while let Some(note) = room.notes.get(place) {
            row.push(if note.asked { note.key.to_ascii_uppercase() } else { note.key });
            place = note.older;
        }
        row
    }

    /// The example of the text. A mark is a big letter here.
    #[test]
    fn four_notes_by_hand() {
        let mut room = Room::new(4);
        for key in "abcd".chars() {
            assert!(room.keep(key, ()).is_none());
        }
        assert_eq!(here(&room), "dcba");
        room.get(&'a');
        room.get(&'c');
        assert_eq!(here(&room), "dCbA");
        assert_eq!(room.keep('e', ()), Some(('b', ()))); // `a` loses its mark, and `b` had none
        assert_eq!(here(&room), "edCa");
        assert_eq!(room.keep('f', ()), Some(('d', ()))); // the hand goes on at `c`
        assert_eq!(here(&room), "feca");
        assert_eq!(room.keep('g', ()), Some(('e', ())));
        assert_eq!(here(&room), "gfca");
    }

    /// The same as above, but as simple as possible, and slow. Both have to say the same.
    struct Slow {
        row: VecDeque<(u32, u32, bool)>, // the newest one in front
        hand: Option<u32>,
    }

    impl Slow {
        fn place(&self, key: u32) -> Option<usize> {
            self.row.iter().position(|note| note.0 == key)
        }

        fn take(&mut self, place: usize) {
            let next = place.checked_sub(1).map(|newer| self.row[newer].0);
            let gone = self.row.remove(place).expect("somebody stands there");
            if self.hand == Some(gone.0) {
                self.hand = next;
            }
        }

        fn keep(&mut self, key: u32, answer: u32, most: usize) {
            if let Some(place) = self.place(key) {
                self.row[place].1 = answer;
                return;
            }
            if self.row.len() == most {
                let oldest = self.row.len() - 1;
                let mut at = self.hand.and_then(|key| self.place(key)).unwrap_or(oldest);
                while self.row[at].2 {
                    self.row[at].2 = false;
                    at = at.checked_sub(1).unwrap_or(oldest);
                }
                self.hand = Some(self.row[at].0);
                self.take(at);
            }
            self.row.push_front((key, answer, false));
        }
    }

    #[test]
    fn quick_and_slow_say_the_same() {
        let (mut quick, mut slow) = (Room::new(7), Slow { row: VecDeque::new(), hand: None });
        let mut dice = 68_u32;
        for turn in 0..200_000 {
            dice = dice.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            let (key, what) = ((dice >> 16) % 15, (dice >> 24) % 10);
            match what {
                0 => {
                    let place = slow.place(key);
                    assert_eq!(quick.wipe(&key), place.map(|place| slow.row[place].1));
                    if let Some(place) = place {
                        slow.take(place);
                    }
                }
                1..5 => {
                    quick.keep(key, turn);
                    slow.keep(key, turn, 7);
                }
                _ => {
                    let place = slow.place(key);
                    assert_eq!(quick.get(&key).copied(), place.map(|place| slow.row[place].1));
                    if let Some(place) = place {
                        slow.row[place].2 = true;
                    }
                }
            }
            assert_eq!(quick.len(), slow.row.len());
        }
    }
}

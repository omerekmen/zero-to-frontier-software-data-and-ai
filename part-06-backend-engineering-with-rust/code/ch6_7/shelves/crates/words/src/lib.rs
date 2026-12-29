//! One card for every word. On it stand the numbers of all notes in which this word occurs.
//!
//! Whoever is looking for a word takes its card, and does not have to read any note. This is an
//! inverted index, the heart of every search engine.

use std::collections::{BTreeSet, HashMap, HashSet};
use std::ops::Range;

/// In which note does it stand, and how often?
type Place = (u32, u32);

/// All cards, and what one has to know in order to judge them.
#[derive(Debug, Default)]
pub struct Cards {
    cards: HashMap<String, Vec<Place>>,
    shorter: HashMap<String, Vec<String>>, // without one letter -> the words that become so
    long: Vec<u32>,                        // the words of each note
    notes: usize,
    words: u64,
}

/// Takes a text apart into words. Capital letters, points and commas do not matter.
pub fn words(text: &str) -> impl Iterator<Item = String> + '_ {
    text.split(|sign: char| !sign.is_alphanumeric())
        .filter(|word| !word.is_empty())
        .map(str::to_lowercase)
}

/// Small words hold a sentence together, but they say nothing about a wallet.
#[must_use]
pub fn is_small(word: &str) -> bool {
    const SMALL: &str = " a an and are at but for had has have i in is it its me my of on or that the \
                         them there they this to was were with ";
    SMALL.split(' ').any(|small| small == word)
}

/// Cuts off the end of a word, so that *ticket* and *tickets* are the same, *wool* and *woollen* too.
/// What remains does not have to be a word. It only has to be the same on both sides.
#[must_use]
pub fn stem(word: &str) -> String {
    let mut word = word.to_owned();
    if let Some(rest) = word.strip_suffix("ies").filter(|rest| rest.len() > 1) {
        word = format!("{rest}y");
    } else if word.len() > 3 && word.ends_with('s') && !word.ends_with("ss") {
        word.pop();
    }
    let ends = ["ing", "ed", "en", "er", "or", "e"];
    if let Some(rest) =
        ends.iter().find_map(|end| word.strip_suffix(end)).filter(|rest| rest.len() > 2)
    {
        word = rest.to_owned();
    }
    let mut last = word.chars().rev();
    if word.len() > 3 && last.next() == last.next() {
        word.pop(); // woollen, wooll, wool
    }
    word
}

impl Cards {
    /// Writes a note onto the cards of its words. The notes have to come in the order of their numbers.
    pub fn add(&mut self, note: u32, words: impl IntoIterator<Item = String>) {
        let mut long = 0;
        for word in words {
            long += 1;
            if !self.cards.contains_key(&word) {
                for shorter in without_one(&word) {
                    self.shorter.entry(shorter).or_default().push(word.clone());
                }
            }
            let card = self.cards.entry(word).or_default();
            match card.last_mut() {
                Some((last, times)) if *last == note => *times += 1,
                _ => card.push((note, 1)),
            }
        }
        self.long.resize(note as usize + 1, 0);
        self.long[note as usize] = long;
        self.notes += 1;
        self.words += u64::from(long);
    }

    /// The best notes for a question, and their points. Each part of the question is a list of words
    /// that mean the same. Only the notes of this range count.
    #[must_use]
    pub fn find(
        &self,
        question: &[Vec<String>],
        among: Range<u32>,
        many: usize,
    ) -> Vec<(u32, f64)> {
        self.judge(question, among, many, |notes, times, long| {
            // BM25: a rare word says more, a second time says a little more, a long note a little less.
            let (all, usual) = (self.notes as f64, self.words as f64 / self.notes as f64);
            let rare = ((all - notes + 0.5) / (notes + 0.5)).ln().max(1e-6);
            rare * times * 2.2 / (times + 1.2 * (0.25 + 0.75 * long / usual))
        })
    }

    /// The same, but every word gives one point, whatever it is.
    #[must_use]
    pub fn count(
        &self,
        question: &[Vec<String>],
        among: Range<u32>,
        many: usize,
    ) -> Vec<(u32, f64)> {
        self.judge(question, among, many, |_, _, _| 1.0)
    }

    /// Goes from card to card, and adds up the points of every note.
    fn judge(
        &self,
        question: &[Vec<String>],
        among: Range<u32>,
        many: usize,
        points: impl Fn(f64, f64, f64) -> f64,
    ) -> Vec<(u32, f64)> {
        let mut sums = vec![0.0; among.len()];
        for same in question {
            let same: BTreeSet<_> = same.iter().collect();
            let cards = same.into_iter().filter_map(|word| self.cards.get(word));
            let (mut notes, mut times) = (0.0, vec![0; among.len()]);
            for card in cards {
                notes += card.len() as f64;
                let from = card.partition_point(|(note, _)| *note < among.start);
                for (note, more) in card[from..].iter().take_while(|(note, _)| *note < among.end) {
                    times[(note - among.start) as usize] += more;
                }
            }
            for (note, times) in among.clone().zip(times).filter(|(_, times)| *times > 0) {
                let long = f64::from(self.long[note as usize]);
                sums[(note - among.start) as usize] += points(notes, f64::from(times), long);
            }
        }
        let mut best: Vec<_> = among.zip(sums).filter(|(_, sum)| *sum > 0.0).collect();
        best.sort_by(|a, b| b.1.total_cmp(&a.1).then(a.0.cmp(&b.0)));
        best.truncate(many);
        best
    }

    /// How this word looks on our cards if somebody has made a slip: one letter is missing, is too much
    /// or is another one, or two neighbours have changed places.
    #[must_use]
    pub fn slips(&self, word: &str) -> Vec<&str> {
        let right = self.on(word);
        self.near(word).filter(|other| self.is_slip(self.on(other), right)).collect()
    }

    /// The other way round: which words of our cards could he mean, if this one is a slip?
    #[must_use]
    pub fn meant(&self, word: &str) -> Vec<&str> {
        let wrong = self.on(word);
        self.near(word).filter(|other| self.is_slip(wrong, self.on(other))).collect()
    }

    /// *Leather* is no slip of *feather*. Slips are rare: they stand in one of a thousand notes at
    /// most, and the right word stands in at least twenty times as many.
    fn is_slip(&self, wrong: usize, right: usize) -> bool {
        wrong * 1_000 <= self.notes && wrong * 20 < right
    }

    /// How many notes stand on its card?
    fn on(&self, word: &str) -> usize {
        self.cards.get(word).map_or(0, Vec::len)
    }

    /// All words with one other letter. If one letter is taken out of both of them, they are the same,
    /// so nobody has to compare this word with all the others. In short words, nearly every slip makes
    /// another word, and we leave them alone.
    fn near(&self, word: &str) -> impl Iterator<Item = &str> {
        let pieces = without_one(word).into_iter().chain([word.to_owned()]);
        let pieces = pieces.filter(|_| word.chars().count() > 3);
        let words = pieces.flat_map(|piece| {
            self.shorter.get(&piece).into_iter().flatten().chain(self.known(&piece))
        });
        let near: BTreeSet<&str> =
            words.map(String::as_str).filter(|other| one_slip(word, other)).collect();
        near.into_iter()
    }

    fn known(&self, word: &str) -> Option<&String> {
        self.cards.get_key_value(word).map(|(word, _)| word)
    }

    /// How many different words are there?
    #[must_use]
    pub fn len(&self) -> usize {
        self.cards.len()
    }

    /// Is there no card yet?
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.cards.is_empty()
    }

    /// How many bytes would all cards need, if only the gaps between the numbers stood on them?
    #[must_use]
    pub fn bytes(&self) -> usize {
        let room = |number: u32| (32 - number.leading_zeros()).max(1).div_ceil(7) as usize;
        let card = |card: &Vec<Place>| {
            let mut last = 0;
            let places = card.iter().map(|(note, times)| {
                let gap = note - std::mem::replace(&mut last, *note);
                room(gap << 1 | u32::from(*times > 1)) + if *times > 1 { room(*times) } else { 0 }
            });
            places.sum::<usize>()
        };
        self.cards.iter().map(|(word, places)| word.len() + 1 + card(places)).sum()
    }
}

/// The word without its first letter, without its second letter, and so on.
fn without_one(word: &str) -> HashSet<String> {
    let without =
        |at: usize| word.char_indices().filter(|(n, _)| *n != at).map(|(_, sign)| sign).collect();
    word.char_indices().map(|(at, _)| without(at)).collect()
}

/// Is there exactly one slip between the two?
fn one_slip(one: &str, other: &str) -> bool {
    let (mut one, mut other): (Vec<_>, Vec<_>) = (one.chars().collect(), other.chars().collect());
    while one.last().is_some_and(|last| Some(last) == other.last()) {
        one.pop();
        other.pop();
    }
    let same = one.iter().zip(&other).take_while(|(a, b)| a == b).count();
    match (&one[same..], &other[same..]) {
        ([_], []) | ([], [_]) | ([_], [_]) => true,
        ([a, b], [c, d]) => a == d && b == c,
        _ => false,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn cards(notes: &[&str]) -> Cards {
        let mut cards = Cards::default();
        (1..).zip(notes).for_each(|(note, text)| cards.add(note, words(text)));
        cards
    }

    fn question(text: &str) -> Vec<Vec<String>> {
        words(text).map(|word| vec![word]).collect()
    }

    #[test]
    fn a_rare_word_says_more() {
        let notes =
            ["A blue hat", "A blue wallet", "The blue scarf, and a feather", "A grey hat", "A key"];
        let cards = cards(&notes);
        let best = cards.find(&question("the hat with a feather"), 1..6, 2);
        assert_eq!(best.iter().map(|(note, _)| *note).collect::<Vec<_>>(), [3, 1]);
        assert_eq!(cards.find(&question("purse"), 1..6, 2), []);
    }

    #[test]
    fn words_that_mean_the_same_are_like_one_word() {
        let cards = cards(&["wallet", "purse, a small purse", "hat"]);
        let same = vec![vec!["purse".to_owned(), "wallet".to_owned()]];
        assert_eq!(cards.count(&same, 1..4, 9), [(1, 1.0), (2, 1.0)]);
        assert_eq!(cards.count(&same, 2..4, 9), [(2, 1.0)]);
    }

    #[test]
    fn ends_do_not_matter() {
        for (one, other) in [
            ("tickets", "ticket"),
            ("woollen", "wool"),
            ("wooden", "wood"),
            ("striped", "stripes"),
            ("sailing", "sailors"),
            ("zipper", "zip"),
            ("opens", "opener"),
            ("cities", "city"),
        ] {
            assert_eq!(stem(one), stem(other), "{one} and {other}");
        }
        assert_eq!(["key", "ring", "bus", "red"].map(stem), ["key", "ring", "bus", "red"]);
    }

    #[test]
    fn a_slip_is_rare_and_there_is_only_one_of_them() {
        assert!(one_slip("crimson", "crimosn") && one_slip("crimson", "crimsn"));
        assert!(one_slip("crimson", "crimsson") && one_slip("crimson", "krimson"));
        assert!(!one_slip("crimson", "crimson") && !one_slip("crimson", "cimrosn"));

        let mut notes = vec!["leather crimson hat"; 600];
        notes.extend(["feather"; 400]);
        notes.push("crimosn haat");
        let cards = cards(&notes);
        assert_eq!((cards.slips("crimson"), cards.meant("crimson")), (vec!["crimosn"], vec![]));
        assert_eq!((cards.slips("crimsno"), cards.meant("crimsno")), (vec![], vec!["crimson"]));
        for word in ["feather", "leather", "hat"] {
            assert_eq!((cards.slips(word), cards.meant(word)), (vec![], vec![]));
        }
    }
}

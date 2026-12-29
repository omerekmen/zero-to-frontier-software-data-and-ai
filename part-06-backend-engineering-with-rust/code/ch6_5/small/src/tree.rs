//! A list that knows the way: a B-tree, and every node of it is one page.

use std::cell::Cell;

/// So many entries fit on one page. It has 8,192 bytes. Its head and its foot need 40 of them. An
/// entry needs 20: eight for the name, eight for the place, and four for a line in the page.
pub const ROOM: usize = (8_192 - 40) / 20;
/// If names come in order, only the last page grows. It is left behind when it is so full.
const LEAF_FULL: usize = ROOM * 9 / 10;
/// The same for a page with signposts.
const INNER_FULL: usize = ROOM * 7 / 10;

/// Where does a row stand? On which page, and in which line of it?
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Place {
    /// The page.
    pub page: u32,
    /// The line.
    pub line: u16,
}

/// Two rows can have the same name. Then their places tell them apart.
type Entry = (u64, Place);

#[derive(Debug)]
enum Page {
    /// Names and their places, in order. And which page comes next?
    Leaf { entries: Vec<Entry>, right: Option<usize> },
    /// Only signposts. Before the first of them, take the first way.
    Inner { signs: Vec<Entry>, ways: Vec<usize> },
}

/// The tree. It counts how many pages somebody had to look at.
#[derive(Debug)]
pub struct Tree {
    pages: Vec<Page>,
    root: usize,
    looks: Cell<usize>,
}

impl Default for Tree {
    fn default() -> Self {
        let leaf = Page::Leaf { entries: vec![], right: None };
        Self { pages: vec![leaf], root: 0, looks: Cell::new(0) }
    }
}

impl Tree {
    /// All places of the names between `first` and `last`. We go down once, and then to the right.
    pub fn find(&self, first: u64, last: u64) -> Vec<Place> {
        let start = (first, Place { page: 0, line: 0 });
        let (mut at, mut found) = (self.root, vec![]);
        loop {
            match self.look(at) {
                Page::Inner { signs, ways } => {
                    at = ways[signs.partition_point(|sign| *sign <= start)];
                }
                Page::Leaf { entries, right } => {
                    let from = entries.partition_point(|entry| *entry < start);
                    for (name, place) in &entries[from..] {
                        if *name > last {
                            return found;
                        }
                        found.push(*place);
                    }
                    let Some(next) = *right else { return found };
                    at = next;
                }
            }
        }
    }

    /// Writes down where a name stands.
    pub fn put(&mut self, name: u64, place: Place) {
        if let Some((sign, right)) = self.put_below(self.root, (name, place), true) {
            // The root was full. A new one grows on top of it, and the tree is one step higher.
            let ways = vec![self.root, right];
            self.root = self.add(Page::Inner { signs: vec![sign], ways });
        }
    }

    /// Puts it somewhere below this page. If the page was full, there is now a second one next to
    /// it, and whoever stands above needs a new signpost.
    fn put_below(&mut self, at: usize, new: Entry, last: bool) -> Option<(Entry, usize)> {
        let (way, below, last) = match &self.pages[at] {
            Page::Leaf { .. } => return self.put_here(at, new, last),
            Page::Inner { signs, ways } => {
                let way = signs.partition_point(|sign| *sign <= new);
                (way, ways[way], last && way == signs.len())
            }
        };
        let (sign, page) = self.put_below(below, new, last)?;
        let Page::Inner { signs, ways } = &mut self.pages[at] else { unreachable!("signposts") };
        signs.insert(way, sign);
        ways.insert(way + 1, page);
        if signs.len() < ROOM {
            return None;
        }
        // The signpost in the middle moves up. It does not stand below any more.
        let cut = if last { INNER_FULL } else { ROOM / 2 };
        let (signs, ways) = (signs.split_off(cut + 1), ways.split_off(cut + 1));
        let Page::Inner { signs: left, .. } = &mut self.pages[at] else { unreachable!() };
        let up = left.pop()?;
        Some((up, self.add(Page::Inner { signs, ways })))
    }

    fn put_here(&mut self, at: usize, new: Entry, last: bool) -> Option<(Entry, usize)> {
        let next = self.pages.len();
        let Page::Leaf { entries, right } = &mut self.pages[at] else { unreachable!("a leaf") };
        let line = entries.partition_point(|entry| *entry < new);
        entries.insert(line, new);
        if entries.len() < ROOM {
            return None;
        }
        let cut = if last { LEAF_FULL } else { ROOM / 2 };
        let entries = entries.split_off(cut);
        let page = Page::Leaf { entries, right: right.replace(next) };
        let Page::Leaf { entries, .. } = &page else { unreachable!("a leaf") };
        Some((entries[0], self.add(page)))
    }

    fn add(&mut self, page: Page) -> usize {
        self.pages.push(page);
        self.pages.len() - 1
    }

    fn look(&self, at: usize) -> &Page {
        self.looks.set(self.looks.get() + 1);
        &self.pages[at]
    }

    /// How many pages were looked at since somebody asked this the last time?
    pub fn looks(&self) -> usize {
        self.looks.take()
    }

    /// How many pages lie on each step, from the root to the leaves?
    #[must_use]
    pub fn steps(&self) -> Vec<usize> {
        let mut step = vec![self.root];
        let mut counts = vec![1];
        while let Page::Inner { .. } = &self.pages[step[0]] {
            let below = step.iter().flat_map(|at| match &self.pages[*at] {
                Page::Inner { ways, .. } => ways.as_slice(),
                Page::Leaf { .. } => &[],
            });
            step = below.copied().collect();
            counts.push(step.len());
        }
        counts
    }
}

#[cfg(test)]
mod tests {
    use super::{Place, Tree};

    /// Always the same dice.
    pub(crate) fn shuffled(n: u64) -> Vec<u64> {
        let mut names: Vec<u64> = (1..=n).collect();
        let mut dice: u64 = 65;
        for i in (1..names.len()).rev() {
            dice ^= dice << 13;
            dice ^= dice >> 7;
            dice ^= dice << 17;
            names.swap(i, (dice % (i as u64 + 1)) as usize);
        }
        names
    }

    fn place(n: u64) -> Place {
        Place { page: (n / 100) as u32, line: (n % 100) as u16 }
    }

    #[test]
    fn everything_can_be_found_again() {
        let mut tree = Tree::default();
        for name in shuffled(50_000) {
            tree.put(name * 2, place(name));
        }
        for name in 1..=50_000 {
            assert_eq!(tree.find(name * 2, name * 2), [place(name)]);
            assert_eq!(tree.find(name * 2 + 1, name * 2 + 1), []);
        }
    }

    #[test]
    fn a_whole_stretch_comes_in_order() {
        let mut tree = Tree::default();
        for name in shuffled(20_000) {
            tree.put(name, place(name));
        }
        let wanted: Vec<Place> = (5_000..=9_000).map(place).collect();
        assert_eq!(tree.find(5_000, 9_000), wanted);
        assert_eq!(tree.find(0, 30_000).len(), 20_000);
    }

    #[test]
    fn many_rows_can_have_the_same_name() {
        let mut tree = Tree::default();
        for n in shuffled(5_000) {
            tree.put(n % 3, place(n));
        }
        let found = tree.find(1, 1);
        assert_eq!(found.len(), 1_667);
        assert!(found.is_sorted());
    }

    #[test]
    fn three_steps_are_enough_for_a_million() {
        let mut tree = Tree::default();
        for name in 1..=1_000_000 {
            tree.put(name, place(name));
        }
        assert_eq!(tree.steps(), [1, 10, 2_733]);
        tree.looks();
        tree.find(654_321, 654_321);
        assert_eq!(tree.looks(), 3);
    }
}

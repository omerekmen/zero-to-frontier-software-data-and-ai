//! Six million ratings, read from the file that python/data.py has downloaded.

use std::path::Path;
use std::{fs, io};

pub const READERS: usize = 53_424;
pub const BOOKS: usize = 10_000;

/// Who gave which book how many stars, the oldest rating first.
#[derive(Clone, Default)]
pub struct Ratings {
    pub reader: Vec<u32>,
    pub book: Vec<u32>,
    pub stars: Vec<u8>,
}

impl Ratings {
    /// Reads lines like `17,4081,5`; numbers in the file start at 1.
    pub fn read(path: &Path) -> io::Result<Self> {
        let mut ratings = Self::default();
        for line in fs::read(path)?.split(|&byte| byte == b'\n').skip(1) {
            let mut fields = line.split(|&byte| byte == b',').map(|field| {
                let digits = field.iter().filter(|byte| byte.is_ascii_digit());
                digits.fold(0u32, |number, byte| 10 * number + u32::from(byte - b'0'))
            });
            let (Some(reader), Some(book), Some(stars)) =
                (fields.next(), fields.next(), fields.next())
            else {
                continue;
            };
            ratings.reader.push(reader - 1);
            ratings.book.push(book - 1);
            ratings.stars.push(stars as u8);
        }
        Ok(ratings)
    }

    pub fn len(&self) -> usize {
        self.reader.len()
    }

    pub fn is_empty(&self) -> bool {
        self.reader.is_empty()
    }

    /// The ratings between two moments, given as shares of all ratings.
    pub fn part(&self, start: f64, stop: f64) -> Self {
        let at = |share: f64| (share * self.len() as f64).round() as usize;
        let rows = at(start)..at(stop);
        Self {
            reader: self.reader[rows.clone()].to_vec(),
            book: self.book[rows.clone()].to_vec(),
            stars: self.stars[rows].to_vec(),
        }
    }

    /// The ratings for which `keep` says yes.
    pub fn pick(&self, keep: impl Fn(usize) -> bool) -> Self {
        let rows: Vec<usize> = (0..self.len()).filter(|&i| keep(i)).collect();
        Self {
            reader: rows.iter().map(|&i| self.reader[i]).collect(),
            book: rows.iter().map(|&i| self.book[i]).collect(),
            stars: rows.iter().map(|&i| self.stars[i]).collect(),
        }
    }

    /// The table of readers and books, with a one for every rating that is good enough.
    pub fn table(&self, least_stars: u8) -> Table {
        let pairs = (0..self.len()).filter(|&i| self.stars[i] >= least_stars);
        Table::new(
            READERS,
            BOOKS,
            pairs.map(|i| (self.reader[i], self.book[i])),
        )
    }
}

/// A table of zeros and ones that stores where the ones are: for every row its columns,
/// in increasing order.
pub struct Table {
    start: Vec<usize>,
    column: Vec<u32>,
    pub width: usize,
}

impl Table {
    pub fn new(
        height: usize,
        width: usize,
        pairs: impl Iterator<Item = (u32, u32)> + Clone,
    ) -> Self {
        let mut start = vec![0; height + 1];
        for (row, _) in pairs.clone() {
            start[row as usize + 1] += 1;
        }
        for row in 0..height {
            start[row + 1] += start[row];
        }
        let mut free = start.clone();
        let mut column = vec![0; start[height]];
        for (row, entry) in pairs {
            column[free[row as usize]] = entry;
            free[row as usize] += 1;
        }
        for row in 0..height {
            column[start[row]..start[row + 1]].sort_unstable();
        }
        Self {
            start,
            column,
            width,
        }
    }

    pub fn height(&self) -> usize {
        self.start.len() - 1
    }

    /// The number of ones.
    pub fn len(&self) -> usize {
        self.column.len()
    }

    pub fn is_empty(&self) -> bool {
        self.column.is_empty()
    }

    pub fn row(&self, row: usize) -> &[u32] {
        &self.column[self.start[row]..self.start[row + 1]]
    }

    /// Rows become columns: for every book, its readers.
    pub fn turned(&self) -> Self {
        let pairs = (0..self.height()).flat_map(|row| {
            self.row(row)
                .iter()
                .map(move |&column| (column, row as u32))
        });
        Self::new(self.width, self.height(), pairs)
    }
}

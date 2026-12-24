//! How far is one word from another one? So many letters must change, come or go.

/// The table of `typo.py`, but only one row of it is ever in the memory.
pub fn distance(a: &[char], b: &[char], row: &mut Vec<u32>) -> u32 {
    row.clear();
    row.extend(0..=b.len() as u32);
    for (i, letter) in a.iter().enumerate() {
        let mut corner = i as u32; // the number above and to the left
        let mut left = corner + 1;
        row[0] = left;
        for (above, other) in row[1..].iter_mut().zip(b) {
            left = (left.min(*above) + 1).min(corner + u32::from(letter != other));
            corner = std::mem::replace(above, left);
        }
    }
    row[b.len()]
}

/// The nearest street, and how far away it is.
pub fn nearest(typed: &str, streets: &[Vec<char>]) -> Option<(u32, usize)> {
    let (typed, mut row): (Vec<char>, _) = (typed.chars().collect(), Vec::new());
    (0..streets.len()).map(|place| (distance(&typed, &streets[place], &mut row), place)).min()
}

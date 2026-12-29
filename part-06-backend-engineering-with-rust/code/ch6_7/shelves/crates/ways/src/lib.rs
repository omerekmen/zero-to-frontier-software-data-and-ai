//! Who is connected with whom, and over how many steps?
//!
//! Every place has a row of neighbours, and all these rows stand in one long list. So one step is one
//! look, and it does not matter how many other places there are.

/// Places, and the ways between them. Every way goes in both directions.
#[derive(Debug, Clone)]
pub struct Ways {
    first: Vec<usize>, // where do the neighbours of a place begin?
    to: Vec<u32>,
}

impl Ways {
    /// Lays out the ways between so many places.
    #[must_use]
    pub fn new(places: usize, links: &[(u32, u32)]) -> Self {
        let mut first = vec![0; places + 1];
        for place in links.iter().flat_map(|(a, b)| [a, b]) {
            first[*place as usize + 1] += 1;
        }
        for place in 0..places {
            first[place + 1] += first[place];
        }
        let (mut free, mut to) = (first.clone(), vec![0; links.len() * 2]);
        for (a, b) in links.iter().flat_map(|(a, b)| [(*a, *b), (*b, *a)]) {
            to[free[a as usize]] = b;
            free[a as usize] += 1;
        }
        Self { first, to }
    }

    /// Who stands next to this one?
    #[must_use]
    pub fn neighbours(&self, place: u32) -> &[u32] {
        &self.to[self.first[place as usize]..self.first[place as usize + 1]]
    }

    /// Everybody whom one can reach in so many steps, and how many it takes. The nearest come first.
    /// Nobody walks through a place that has more than `most` neighbours: at a station, everybody is
    /// a neighbour of everybody.
    #[must_use]
    pub fn reach(&self, from: u32, steps: u32, most: usize) -> Vec<(u32, u32)> {
        let mut seen = vec![false; self.first.len() - 1];
        seen[from as usize] = true;
        let mut found = vec![(from, 0)];
        let mut next = 0;
        while let Some(&(place, step)) = found.get(next) {
            next += 1;
            if step == steps || self.neighbours(place).len() > most {
                continue;
            }
            for neighbour in self.neighbours(place) {
                if !std::mem::replace(&mut seen[*neighbour as usize], true) {
                    found.push((*neighbour, step + 1));
                }
            }
        }
        found
    }

    /// In how many different ways can one walk so many steps? Whoever does not remember where he has
    /// been walks all of them.
    #[must_use]
    pub fn walks(&self, from: u32, steps: u32) -> u64 {
        let mut now = vec![0; self.first.len() - 1];
        now[from as usize] = 1;
        for _ in 0..steps {
            let mut next = vec![0; now.len()];
            for (place, walks) in now.iter().enumerate().filter(|(_, walks)| **walks > 0) {
                for neighbour in self.neighbours(place as u32) {
                    next[*neighbour as usize] += walks;
                }
            }
            now = next;
        }
        now.iter().sum()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// 0 - 1 - 2 - 3 - 0 is a square, 4 hangs on 3, and 5 stands alone.
    fn square() -> Ways {
        Ways::new(6, &[(0, 1), (1, 2), (2, 3), (3, 0), (3, 4)])
    }

    #[test]
    fn everybody_is_found_once_and_on_the_shortest_way() {
        assert_eq!(square().neighbours(3), [2, 0, 4]);
        assert_eq!(square().reach(1, 9, 9), [(1, 0), (0, 1), (2, 1), (3, 2), (4, 3)]);
        assert_eq!(square().reach(1, 1, 9), [(1, 0), (0, 1), (2, 1)]);
        assert_eq!(square().reach(5, 9, 9), [(5, 0)]);
    }

    #[test]
    fn nobody_walks_through_a_station() {
        assert_eq!(square().reach(1, 9, 2), [(1, 0), (0, 1), (2, 1), (3, 2)]);
    }

    #[test]
    fn whoever_forgets_walks_in_circles() {
        assert_eq!(
            (0..5).map(|steps| square().walks(4, steps)).collect::<Vec<_>>(),
            [1, 1, 3, 5, 13]
        );
    }
}

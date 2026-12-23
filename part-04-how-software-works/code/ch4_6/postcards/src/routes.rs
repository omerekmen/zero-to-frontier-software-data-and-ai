//! Which entry of a router's table fits best? Three ways to find it.

/// All addresses whose first `length` bits are those of `network` go to `goal`.
#[derive(Clone, Copy)]
pub struct Entry {
    pub network: u32,
    pub length: u8,
    pub goal: u16,
}

/// The first `length` bits are ones.
pub fn mask(length: u8) -> u32 {
    u32::MAX.checked_shl(32 - u32::from(length)).unwrap_or(0)
}

/// Looks at every entry, and remembers the longest one that fits.
pub fn one_by_one(entries: &[Entry], address: u32) -> Option<u16> {
    let fits = |entry: &&Entry| address & mask(entry.length) == entry.network;
    entries.iter().filter(fits).max_by_key(|entry| entry.length).map(|entry| entry.goal)
}

const NONE: u16 = u16::MAX;

/// A tree with one step for every bit of the address.
pub struct Tree {
    nodes: Vec<([u32; 2], u16)>, // where 0 and 1 lead, and the goal of the network that ends here
}

impl Tree {
    pub fn new(entries: &[Entry]) -> Self {
        let mut nodes = vec![([0; 2], NONE)];
        for entry in entries {
            let mut place = 0;
            for depth in 0..entry.length {
                let bit = (entry.network >> (31 - depth)) as usize & 1;
                if nodes[place].0[bit] == 0 {
                    nodes[place].0[bit] = u32::try_from(nodes.len()).unwrap();
                    nodes.push(([0; 2], NONE));
                }
                place = nodes[place].0[bit] as usize;
            }
            nodes[place].1 = entry.goal;
        }
        Self { nodes }
    }

    pub fn look_up(&self, address: u32) -> Option<u16> {
        let (mut place, mut best) = (0, NONE);
        for depth in 0..=32 {
            let (ways, goal) = self.nodes[place];
            if goal != NONE {
                best = goal; // the deeper, the longer
            }
            if depth == 32 {
                break;
            }
            place = ways[(address >> (31 - depth)) as usize & 1] as usize;
            if place == 0 {
                break;
            }
        }
        (best != NONE).then_some(best)
    }

    pub fn bytes(&self) -> usize {
        self.nodes.len() * size_of::<([u32; 2], u16)>()
    }
}

const MORE: u32 = 1 << 31;

/// One place for each of the 16 million networks of 24 bits. The answer already stands there.
/// Longer entries get a small table of their own, with 256 places.
pub struct BigTable {
    first: Vec<u32>,
    second: Vec<[u16; 256]>,
}

impl BigTable {
    pub fn new(entries: &[Entry]) -> Self {
        let mut first = vec![u32::from(NONE); 1 << 24];
        let mut second: Vec<[u16; 256]> = Vec::new();
        let mut entries = entries.to_vec();
        entries.sort_by_key(|entry| entry.length); // the longer ones write over the shorter ones
        for entry in entries {
            let start = (entry.network >> 8) as usize;
            if entry.length <= 24 {
                let places = 1 << (24 - entry.length);
                first[start..start + places].fill(u32::from(entry.goal));
                continue;
            }
            if first[start] & MORE == 0 {
                let before = u16::try_from(first[start]).unwrap();
                first[start] = MORE | u32::try_from(second.len()).unwrap();
                second.push([before; 256]);
            }
            let small = &mut second[(first[start] & !MORE) as usize];
            let from = (entry.network & 0xff) as usize;
            small[from..from + (1 << (32 - entry.length))].fill(entry.goal);
        }
        Self { first, second }
    }

    pub fn look_up(&self, address: u32) -> Option<u16> {
        let found = self.first[(address >> 8) as usize];
        let goal = if found & MORE == 0 {
            found as u16
        } else {
            self.second[(found & !MORE) as usize][(address & 0xff) as usize]
        };
        (goal != NONE).then_some(goal)
    }

    pub fn bytes(&self) -> usize {
        self.first.len() * size_of::<u32>() + self.second.len() * size_of::<[u16; 256]>()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::world::Dice;

    #[test]
    fn all_three_ways_agree() {
        let mut dice = Dice(7);
        let mut entries: Vec<Entry> = Vec::new();
        for goal in 0..3_000 {
            let length = (dice.number() % 33) as u8;
            // Only a few different beginnings, so that many entries lie inside of others.
            let network = dice.number() as u32 & 0x0707_ffff & mask(length);
            if !entries.iter().any(|e| (e.network, e.length) == (network, length)) {
                entries.push(Entry { network, length, goal });
            }
        }
        let (tree, table) = (Tree::new(&entries), BigTable::new(&entries));
        for _ in 0..20_000 {
            let address = dice.number() as u32 & 0x0f0f_ffff;
            let right = one_by_one(&entries, address);
            assert_eq!(tree.look_up(address), right);
            assert_eq!(table.look_up(address), right);
        }
    }
}

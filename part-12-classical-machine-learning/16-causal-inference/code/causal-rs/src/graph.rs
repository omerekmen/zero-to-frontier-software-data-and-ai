//! Causal graphs with up to 64 nodes. A set of nodes is one number with 64 bits.

pub type Set = u64;

pub struct Graph {
    /// The direct causes of every node.
    causes: Vec<Set>,
}

fn members(mut set: Set) -> impl Iterator<Item = usize> {
    std::iter::from_fn(move || {
        let first = set.trailing_zeros() as usize;
        set &= set.wrapping_sub(1);
        (first < 64).then_some(first)
    })
}

/// Follows the links from a set until nothing new turns up.
fn spread(links: &[Set], start: Set, blocked: Set) -> Set {
    let (mut found, mut new) = (blocked, start & !blocked);
    while new != 0 {
        found |= new;
        new = members(new).fold(0, |all, node| all | links[node]) & !found;
    }
    found
}

impl Graph {
    pub fn new(nodes: usize, arrows: &[(usize, usize)]) -> Self {
        let mut causes = vec![0; nodes];
        arrows.iter().for_each(|&(from, to)| causes[to] |= 1 << from);
        Self { causes }
    }

    /// Are all paths between a and b blocked if some nodes are held fixed (d-separation)?
    pub fn separated(&self, a: usize, b: usize, fixed: Set) -> bool {
        let keep = spread(&self.causes, 1 << a | 1 << b | fixed, 0);
        let mut links = [0; 64];
        for node in members(keep) {
            let family = self.causes[node] | 1 << node;
            members(family).for_each(|member| links[member] |= family);
        }
        spread(&links, 1 << a, fixed) & 1 << b == 0
    }

    /// All smallest sets of columns that make a comparison fair (backdoor criterion).
    pub fn fair_sets(&self, cause: usize, effect: usize, hidden: Set) -> Vec<Set> {
        let mut cut = Self { causes: self.causes.clone() };
        cut.causes.iter_mut().for_each(|causes| *causes &= !(1 << cause));
        let taken = hidden | 1 << cause | 1 << effect;
        let allowed: Vec<Set> = (0..self.causes.len())
            .filter(|&node| taken & 1 << node == 0)
            .filter(|&node| spread(&self.causes, 1 << node, 0) & 1 << cause == 0)
            .map(|node| 1 << node)
            .collect();
        let mut fair: Vec<Set> = Vec::new();
        for size in 0..=allowed.len() {
            choose(&allowed, size, 0, &mut |chosen| {
                let smaller = fair.iter().any(|known| known & chosen == *known);
                if !smaller && cut.separated(cause, effect, chosen) {
                    fair.push(chosen);
                }
            });
        }
        fair
    }
}

/// Calls `visit` with every set of `size` nodes, added to `chosen`.
fn choose(nodes: &[Set], size: usize, chosen: Set, visit: &mut impl FnMut(Set)) {
    if size == 0 {
        return visit(chosen);
    }
    for (i, node) in nodes.iter().enumerate().take(nodes.len() + 1 - size) {
        choose(&nodes[i + 1..], size - 1, chosen | node, visit);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn chain_fork_and_collider() {
        let chain = Graph::new(3, &[(0, 1), (1, 2)]);
        let fork = Graph::new(3, &[(1, 0), (1, 2)]);
        let collider = Graph::new(4, &[(0, 1), (2, 1), (1, 3)]);
        for graph in [chain, fork] {
            assert!(!graph.separated(0, 2, 0));
            assert!(graph.separated(0, 2, 1 << 1));
        }
        assert!(collider.separated(0, 2, 0));
        assert!(!collider.separated(0, 2, 1 << 1));
        assert!(!collider.separated(0, 2, 1 << 3)); // the effect of a collider opens it too
    }

    #[test]
    fn the_coupon_needs_only_loyalty() {
        // 0 loyalty, 1 past spending, 2 region, 3 thrift, 4 income, 5 newsletter, 6 coupon,
        // 7 visits, 8 spending, 9 thanks
        let arrows = [
            (3, 5),
            (4, 5),
            (0, 6),
            (2, 6),
            (3, 6),
            (6, 7),
            (6, 8),
            (7, 8),
            (0, 8),
            (1, 8),
            (4, 8),
            (6, 9),
            (8, 9),
        ];
        let graph = Graph::new(10, &arrows);
        assert_eq!(graph.fair_sets(6, 8, 1 << 3 | 1 << 4), [1 << 0]);
    }

    #[test]
    fn two_ways_to_be_fair() {
        // 0 -> 1 -> treatment 2 -> outcome 3 <- 0: either 0 or 1 is enough
        let graph = Graph::new(4, &[(0, 1), (1, 2), (2, 3), (0, 3)]);
        assert_eq!(graph.fair_sets(2, 3, 0), [1 << 0, 1 << 1]);
    }
}

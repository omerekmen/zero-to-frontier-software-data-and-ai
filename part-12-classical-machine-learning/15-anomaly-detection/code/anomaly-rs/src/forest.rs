//! Isolation forest with flat trees: cut at random until every row is alone.

use crate::{parallel, random::Random, rows::Rows};

/// A cut: rows with a value up to `cut` go to `left`, the others to `left + 1`. In a leaf
/// `left` is 0 and `cut` holds the number of cuts to get here.
#[derive(Clone, Copy, Debug)]
struct Node {
    column: u32,
    left: u32,
    cut: f32,
}

impl Node {
    const EMPTY: Self = Self { column: 0, left: 0, cut: 0.0 };
}

pub struct Forest {
    trees: Vec<Vec<Node>>,
    usual: f32,
}

/// The mean number of cuts that separate one of `n` rows from the others.
pub fn usual(n: usize) -> f64 {
    2.0 * (2..=n).map(|k| 1.0 / k as f64).sum::<f64>()
}

impl Forest {
    pub fn fit(known: &Rows, trees: usize, rows: usize, seed: u64, threads: usize) -> Self {
        let rows = rows.min(known.len());
        let depth = rows.next_power_of_two().ilog2();
        let trees = parallel::collect(trees, threads, |range| {
            range
                .map(|tree| {
                    let mut random = Random::new(seed ^ ((tree as u64) << 32));
                    let mut some = random.choose(rows, known.len());
                    let mut tree = Sapling { known, depth, random, nodes: vec![Node::EMPTY] };
                    tree.grow(&mut some, 0, 0);
                    tree.nodes
                })
                .collect()
        });
        Self { trees, usual: usual(rows) as f32 }
    }

    /// Scores between 0 and 1; about 0.5 is normal.
    pub fn score(&self, new: &Rows, threads: usize) -> Vec<f32> {
        parallel::collect(new.len(), threads, |range| {
            let mut cuts = vec![0.0f32; range.len()];
            for tree in &self.trees {
                for (sum, i) in cuts.iter_mut().zip(range.clone()) {
                    *sum += walk(tree, new.row(i));
                }
            }
            let scale = -1.0 / (self.trees.len() as f32 * self.usual);
            cuts.into_iter().map(|sum| (sum * scale).exp2()).collect()
        })
    }
}

fn walk(tree: &[Node], row: &[f32]) -> f32 {
    let mut node = tree[0];
    while node.left != 0 {
        let right = u32::from(row[node.column as usize] > node.cut);
        node = tree[(node.left + right) as usize];
    }
    node.cut
}

/// A tree that is still growing.
struct Sapling<'a> {
    known: &'a Rows,
    depth: u32,
    random: Random,
    nodes: Vec<Node>,
}

impl Sapling<'_> {
    /// Cuts the rows `some` at node `at`, and then both sides.
    fn grow(&mut self, some: &mut [usize], at: usize, level: u32) {
        let known = self.known;
        let range = |j: usize| {
            let (mut low, mut high) = (f32::INFINITY, f32::NEG_INFINITY);
            for &i in some.iter() {
                low = low.min(known.row(i)[j]);
                high = high.max(known.row(i)[j]);
            }
            (low < high).then_some((j, low, high))
        };
        let columns = if level < self.depth { known.width } else { 0 };
        let open: Vec<_> = (0..columns).filter_map(range).collect();
        if open.is_empty() {
            self.nodes[at].cut = level as f32 + usual(some.len()) as f32;
            return;
        }
        let (column, low, high) = open[self.random.below(open.len())];
        let cut = (low + self.random.uniform() * (high - low)).min(high.next_down());
        some.sort_unstable_by_key(|&i| known.row(i)[column] > cut);
        let middle = some.partition_point(|&i| known.row(i)[column] <= cut);
        let left = self.nodes.len();
        self.nodes[at] = Node { column: column as u32, left: left as u32, cut };
        self.nodes.extend([Node::EMPTY; 2]);
        self.grow(&mut some[..middle], left, level + 1);
        self.grow(&mut some[middle..], left + 1, level + 1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn four_values_need_as_many_cuts_as_the_formula_says() {
        let line = Rows::new(1, vec![0.0, 1.0, 2.0, 10.0]);
        let mut tree = Sapling { known: &line, depth: 99, random: Random::new(3), nodes: vec![] };
        let mut cuts = [0.0; 4];
        for _ in 0..100_000 {
            tree.nodes = vec![Node::EMPTY];
            tree.grow(&mut [0, 1, 2, 3], 0, 0);
            for (i, sum) in cuts.iter_mut().enumerate() {
                *sum += f64::from(walk(&tree.nodes, line.row(i))) / 100_000.0;
            }
        }
        for (mean, expected) in cuts.into_iter().zip([2.3, 2.889, 2.5, 1.211]) {
            assert!((mean - expected).abs() < 0.01, "{mean} for {expected}");
        }
    }

    #[test]
    fn usual_depth() {
        assert_eq!(usual(1), 0.0);
        assert_eq!(usual(2), 1.0);
        assert!((usual(4) - 13.0 / 6.0).abs() < 1e-12);
    }

    #[test]
    fn equal_rows_end_in_one_leaf() {
        let same = Rows::new(2, vec![1.0; 20]);
        let forest = Forest::fit(&same, 3, 10, 0, 1);
        assert!(forest.trees.iter().all(|tree| tree.len() == 1));
        assert_eq!(forest.score(&same, 1), vec![0.5; 10]);
    }
}

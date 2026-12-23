//! A causal forest. Its trees look for groups in which the treatment works differently. One
//! half of the rows decides where to cut, and the other half says how large the effects are,
//! so that no tree judges its own choice (honesty; Athey and Imbens, 2016).

use crate::{parallel, random::Random, rows::Rows};

const BINS: usize = 64;

/// How many people, and the sum of their outcomes: first without the treatment, then with it.
#[derive(Clone, Copy, Debug, Default)]
struct Group {
    count: [f32; 2],
    sum: [f32; 2],
}

impl Group {
    /// Adds another group, or takes it away if `times` is -1.
    fn plus(mut self, other: &Self, times: f32) -> Self {
        for side in 0..2 {
            self.count[side] += times * other.count[side];
            self.sum[side] += times * other.sum[side];
        }
        self
    }

    fn size(&self) -> f32 {
        self.count[0] + self.count[1]
    }

    fn effect(&self) -> f32 {
        self.sum[1] / self.count[1] - self.sum[0] / self.count[0]
    }
}

/// Rows with a value up to `cut` go to node `left`, the others to `left + 1`. In a leaf
/// `left` is 0, and `column` is the number of its group.
#[derive(Clone, Copy, Debug)]
struct Node {
    column: u32,
    left: u32,
    cut: f32,
}

#[derive(Default)]
struct Tree {
    nodes: Vec<Node>,
    groups: Vec<Group>,
}

#[derive(Clone, Copy)]
pub struct Settings {
    pub trees: usize,
    /// The columns that are tried for each cut.
    pub columns: usize,
    /// The people with and without the treatment that must stay on both sides of a cut.
    pub leaf: f32,
    pub seed: u64,
}

pub struct Forest(Vec<Tree>);

impl Forest {
    pub fn fit(x: &Rows, treated: &[bool], y: &[f32], settings: Settings, threads: usize) -> Self {
        let columns: Vec<Column> = (0..x.width).map(|j| Column::new(x, j)).collect();
        Self(parallel::collect(settings.trees, threads, |range| {
            range
                .map(|tree| {
                    let mut random = Random::new(settings.seed ^ ((tree as u64) << 32));
                    let mut some = random.sample(x.len() / 2, x.len());
                    let (cut, judge) = some.split_at_mut(x.len() / 4);
                    let tree = Tree::default();
                    let mut sapling =
                        Sapling { columns: &columns, treated, y, settings, random, tree };
                    sapling.tree.nodes.push(Node { column: 0, left: 0, cut: 0.0 });
                    sapling.grow(cut, judge, 0);
                    sapling.tree
                })
                .collect()
        }))
    }

    /// The effect for every row: its leaves are laid together, each with the same weight.
    pub fn predict(&self, new: &Rows, threads: usize) -> Vec<f32> {
        parallel::collect(new.len(), threads, |range| {
            let mut all = vec![Group::default(); range.len()];
            for tree in &self.0 {
                for (sum, i) in all.iter_mut().zip(range.clone()) {
                    let group = &tree.groups[tree.leaf(new.row(i))];
                    *sum = sum.plus(group, 1.0 / group.size().max(1.0));
                }
            }
            all.iter().map(Group::effect).collect()
        })
    }
}

impl Tree {
    fn leaf(&self, row: &[f32]) -> usize {
        let mut node = self.nodes[0];
        while node.left != 0 {
            let right = u32::from(row[node.column as usize] > node.cut);
            node = self.nodes[(node.left + right) as usize];
        }
        node.column as usize
    }
}

/// A column whose values are replaced by the number of their bin.
struct Column {
    codes: Vec<u8>,
    /// The largest value of every bin but the last.
    cuts: Vec<f32>,
}

impl Column {
    fn new(x: &Rows, j: usize) -> Self {
        let values: Vec<f32> = (0..x.len()).map(|i| x.row(i)[j]).collect();
        let mut sorted = values.clone();
        sorted.sort_unstable_by(f32::total_cmp);
        let mut different = sorted.clone();
        different.dedup();
        let mut cuts = if different.len() <= BINS {
            different
        } else {
            (1..=BINS).map(|k| sorted[k * sorted.len() / BINS - 1]).collect()
        };
        cuts.dedup();
        cuts.pop();
        let codes = values.iter().map(|v| cuts.partition_point(|cut| cut < v) as u8).collect();
        Self { codes, cuts }
    }
}

/// A tree that is still growing.
struct Sapling<'a> {
    columns: &'a [Column],
    treated: &'a [bool],
    y: &'a [f32],
    settings: Settings,
    random: Random,
    tree: Tree,
}

impl Sapling<'_> {
    fn grow(&mut self, cut: &mut [u32], judge: &mut [u32], at: usize) {
        let Some((column, bin)) = self.best(cut) else {
            let mut group = Group::default();
            for &i in judge.iter() {
                let (i, side) = (i as usize, usize::from(self.treated[i as usize]));
                group.count[side] += 1.0;
                group.sum[side] += self.y[i];
            }
            self.tree.nodes[at].column = self.tree.groups.len() as u32;
            self.tree.groups.push(group);
            return;
        };
        let Column { codes, cuts } = &self.columns[column];
        let [(a, b), (c, d)] = [cut, judge].map(|rows| {
            rows.sort_unstable_by_key(|&i| codes[i as usize] > bin);
            let middle = rows.partition_point(|&i| codes[i as usize] <= bin);
            rows.split_at_mut(middle)
        });
        let left = self.tree.nodes.len();
        let node = Node { column: column as u32, left: left as u32, cut: cuts[usize::from(bin)] };
        self.tree.nodes[at] = node;
        self.tree.nodes.extend([node; 2].map(|node| Node { left: 0, ..node }));
        self.grow(a, c, left);
        self.grow(b, d, left + 1);
    }

    /// The cut that makes the effects on its two sides as different as possible.
    fn best(&mut self, rows: &[u32]) -> Option<(usize, u8)> {
        let (mut best, mut most) = (None, 0.0);
        for j in self.random.choose(self.settings.columns, self.columns.len()) {
            let Column { codes, cuts } = &self.columns[j];
            let mut bins = [Group::default(); BINS];
            for i in rows.iter().map(|&i| i as usize) {
                let (bin, side) = (&mut bins[usize::from(codes[i])], usize::from(self.treated[i]));
                bin.count[side] += 1.0;
                bin.sum[side] += self.y[i];
            }
            let whole = bins.iter().fold(Group::default(), |sum, bin| sum.plus(bin, 1.0));
            let mut left = Group::default();
            for (code, bin) in bins[..cuts.len()].iter().enumerate() {
                left = left.plus(bin, 1.0);
                let right = whole.plus(&left, -1.0);
                let sides = left.count.iter().chain(&right.count);
                let gain = left.size() * right.size() * (left.effect() - right.effect()).powi(2);
                if sides.copied().all(|n| n >= self.settings.leaf) && gain > most {
                    (best, most) = (Some((j, code as u8)), gain);
                }
            }
        }
        best
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const SETTINGS: Settings = Settings { trees: 100, columns: 2, leaf: 10.0, seed: 1 };

    /// Everybody gains 1 from the treatment if the first column is positive, otherwise nothing.
    fn world(n: usize, step: f32) -> (Rows, Vec<bool>, Vec<f32>) {
        let mut random = Random::new(7);
        let mut number = || 2.0 * random.uniform() - 1.0;
        let x = Rows::new(3, (0..3 * n).map(|_| number()).collect());
        let treated: Vec<bool> = (0..n).map(|_| number() > 0.0).collect();
        let gain = |i: usize| if treated[i] && x.row(i)[0] > 0.0 { step } else { 0.0 };
        let y = (0..n).map(|i| gain(i) + x.row(i)[1] + number()).collect();
        (x, treated, y)
    }

    #[test]
    fn finds_the_group_that_gains() {
        let (x, treated, y) = world(8000, 1.0);
        let forest = Forest::fit(&x, &treated, &y, SETTINGS, 2);
        let new = Rows::new(3, vec![-0.6, 0.0, 0.0, 0.6, 0.0, 0.0]);
        let effects = forest.predict(&new, 1);
        assert!(effects[0].abs() < 0.12 && (effects[1] - 1.0).abs() < 0.12, "{effects:?}");
    }

    #[test]
    fn finds_nothing_where_nothing_is() {
        let (x, treated, y) = world(8000, 0.0);
        let effects = Forest::fit(&x, &treated, &y, SETTINGS, 2).predict(&x, 2);
        let mean = effects.iter().sum::<f32>() / effects.len() as f32;
        let largest = effects.iter().fold(0.0f32, |most, e| most.max((e - mean).abs()));
        assert!(mean.abs() < 0.05 && largest < 0.25, "{mean} {largest}");
    }

    #[test]
    fn threads_do_not_change_the_answer() {
        let (x, treated, y) = world(500, 1.0);
        let [one, three] =
            [1, 3].map(|n| Forest::fit(&x, &treated, &y, SETTINGS, n).predict(&x, n));
        assert_eq!(one, three);
    }
}

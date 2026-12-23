//! Random forests for two classes (Breiman, 2001): fully grown Gini trees on bootstrap
//! samples, a few random features per split, and one thread per core.

use crate::{Matrix, Rng, Tree, add_predictions, between};
use std::sync::atomic::{AtomicUsize, Ordering};

#[derive(Clone, Copy, Debug)]
pub struct Params {
    pub trees: usize,
    /// features tried per split, drawn at random; all of them is bagging
    pub features: usize,
    pub min_leaf: usize,
    pub seed: u64,
    pub threads: usize,
}

pub struct Forest {
    pub trees: Vec<Tree>,
    /// for each training row, the mean prediction of the trees whose sample missed it
    pub out_of_bag: Vec<Option<f32>>,
}

impl Forest {
    /// Threads take the next tree from a shared counter. Every tree has its own seed, so
    /// the forest does not depend on how many threads grow it.
    pub fn fit(x: &Matrix, y: &[bool], p: &Params) -> Self {
        assert_eq!(x.rows, y.len());
        let counter = AtomicUsize::new(0);
        let work = || {
            let mut grown = Vec::new();
            loop {
                let t = counter.fetch_add(1, Ordering::Relaxed);
                if t >= p.trees {
                    return grown;
                }
                grown.push((t, Grower::grow_tree(x, y, p, t)));
            }
        };
        let mut grown = std::thread::scope(|scope| {
            let workers: Vec<_> = (0..p.threads).map(|_| scope.spawn(work)).collect();
            let results = workers
                .into_iter()
                .map(|w| w.join().expect("a worker failed"));
            results.flatten().collect::<Vec<_>>()
        });
        grown.sort_unstable_by_key(|(t, _)| *t);

        let mut votes = vec![(0.0f32, 0u32); x.rows];
        let mut trees = Vec::with_capacity(p.trees);
        for (_, (tree, missed)) in grown {
            for i in missed {
                votes[i].0 += tree.walk(|j| x.column(j)[i]);
                votes[i].1 += 1;
            }
            trees.push(tree);
        }
        let mean = |(sum, n): (f32, u32)| (n > 0).then(|| sum / n as f32);
        Self {
            trees,
            out_of_bag: votes.into_iter().map(mean).collect(),
        }
    }

    /// The mean of the trees' leaf shares: an estimate of P(y = true).
    pub fn probability(&self, row: &[f32]) -> f32 {
        self.trees.iter().map(|t| t.value(row)).sum::<f32>() / self.trees.len() as f32
    }

    /// The probabilities of many rows, stored one after the other.
    pub fn probabilities(&self, rows: &[f32], cols: usize) -> Vec<f32> {
        let mut out = vec![0.0; rows.len() / cols];
        add_predictions(&self.trees, rows, cols, &mut out);
        out.iter_mut().for_each(|p| *p /= self.trees.len() as f32);
        out
    }
}

struct Grower<'a> {
    x: &'a Matrix,
    y: &'a [bool],
    p: &'a Params,
    rng: Rng,
    tree: Tree,
    features: Vec<usize>,
    pairs: Vec<(f32, bool)>,
}

impl<'a> Grower<'a> {
    /// Tree number t and the rows that its bootstrap sample missed.
    fn grow_tree(x: &'a Matrix, y: &'a [bool], p: &'a Params, t: usize) -> (Tree, Vec<usize>) {
        let mut rng = Rng(p.seed.wrapping_add((t as u64) << 32));
        let mut rows: Vec<u32> = (0..x.rows).map(|_| rng.below(x.rows) as u32).collect();
        let mut seen = vec![false; x.rows];
        rows.iter().for_each(|&i| seen[i as usize] = true);
        let mut grower = Self {
            x,
            y,
            p,
            rng,
            tree: Tree::single_leaf(0.0),
            features: (0..x.cols).collect(),
            pairs: Vec::with_capacity(x.rows),
        };
        grower.grow(0, &mut rows);
        (grower.tree, (0..x.rows).filter(|&i| !seen[i]).collect())
    }

    fn grow(&mut self, k: usize, rows: &mut [u32]) {
        let positive = rows.iter().filter(|&&i| self.y[i as usize]).count();
        self.tree.nodes[k].value = positive as f32 / rows.len() as f32;
        if positive == 0 || positive == rows.len() || rows.len() < 2 * self.p.min_leaf {
            return;
        }
        let Some((feature, threshold)) = self.best_split(rows, positive) else {
            return;
        };
        let column = self.x.column(feature);
        let mut n_left = 0;
        for t in 0..rows.len() {
            if column[rows[t] as usize] < threshold {
                rows.swap(n_left, t);
                n_left += 1;
            }
        }
        let left = self.tree.split(k, feature, threshold, false);
        let (a, b) = rows.split_at_mut(n_left);
        self.grow(left, a);
        self.grow(left + 1, b);
    }

    /// The split with the lowest weighted Gini impurity, which is the one with the largest
    /// sum of (positives)^2 / (rows) over the two sides. Draws features at random until
    /// `features` of them have been tried and at least one could split the node.
    fn best_split(&mut self, rows: &[u32], positive: usize) -> Option<(usize, f32)> {
        let (n, cols) = (rows.len(), self.x.cols);
        let square = |positive: usize, rows: usize| (positive * positive) as f64 / rows as f64;
        let mut best = (f64::NEG_INFINITY, None);
        for tried in 0..cols {
            if tried >= self.p.features && best.1.is_some() {
                break;
            }
            let pick = tried + self.rng.below(cols - tried);
            self.features.swap(tried, pick);
            let feature = self.features[tried];
            let column = self.x.column(feature);
            self.pairs.clear();
            let pairs = rows
                .iter()
                .map(|&i| (column[i as usize], self.y[i as usize]));
            self.pairs.extend(pairs);
            self.pairs.sort_unstable_by(|a, b| a.0.total_cmp(&b.0));
            let mut left = 0;
            for k in 1..n {
                left += usize::from(self.pairs[k - 1].1);
                let (low, high) = (self.pairs[k - 1].0, self.pairs[k].0);
                if low == high || k < self.p.min_leaf || n - k < self.p.min_leaf {
                    continue;
                }
                let score = square(left, k) + square(positive - left, n - k);
                if score > best.0 {
                    best = (score, Some((feature, between(low, high))));
                }
            }
        }
        best.1
    }
}

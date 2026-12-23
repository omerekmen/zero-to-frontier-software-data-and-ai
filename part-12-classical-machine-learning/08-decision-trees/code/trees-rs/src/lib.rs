//! Classification trees from scratch (CART, Breiman et al., 1984): greedy binary splits found
//! either exactly, by sorting each feature's values in every node, or from histograms of
//! binned values, as LightGBM and scikit-learn's HistGradientBoosting do.

/// Points stored row by row as f32 (as scikit-learn stores them), with labels 0..k.
pub struct Data {
    pub x: Vec<f32>,
    pub dim: usize,
    pub y: Vec<u8>,
    pub n_classes: usize,
}

impl Data {
    pub fn new(x: Vec<f32>, dim: usize, y: Vec<u8>) -> Self {
        assert_eq!(x.len(), dim * y.len());
        let n_classes = y.iter().map(|&c| c as usize + 1).max().unwrap_or(1);
        Self {
            x,
            dim,
            y,
            n_classes,
        }
    }

    pub fn len(&self) -> usize {
        self.y.len()
    }

    pub fn is_empty(&self) -> bool {
        self.y.is_empty()
    }

    pub fn get(&self, i: usize, j: usize) -> f32 {
        self.x[i * self.dim + j]
    }

    pub fn row(&self, i: usize) -> &[f32] {
        &self.x[i * self.dim..(i + 1) * self.dim]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Criterion {
    Gini,
    Entropy,
}

#[derive(Clone, Copy, Debug)]
pub struct Params {
    pub criterion: Criterion,
    pub max_depth: Option<usize>,
    pub min_samples_leaf: usize,
}

impl Default for Params {
    fn default() -> Self {
        Self {
            criterion: Criterion::Gini,
            max_depth: None,
            min_samples_leaf: 1,
        }
    }
}

/// Impurity of a node from its class counts.
pub fn impurity(counts: &[u32], criterion: Criterion) -> f64 {
    let n: u32 = counts.iter().sum();
    if n == 0 {
        return 0.0;
    }
    let n = f64::from(n);
    match criterion {
        Criterion::Gini => {
            1.0 - counts
                .iter()
                .map(|&c| (f64::from(c) / n).powi(2))
                .sum::<f64>()
        }
        Criterion::Entropy => -counts
            .iter()
            .filter(|&&c| c > 0)
            .map(|&c| {
                let p = f64::from(c) / n;
                p * p.log2()
            })
            .sum::<f64>(),
    }
}

/// n_left * impurity(left) + n_right * impurity(right): what a split minimizes.
fn split_cost(left: &[u32], right: &[u32], criterion: Criterion) -> f64 {
    let nl: u32 = left.iter().sum();
    let nr: u32 = right.iter().sum();
    f64::from(nl) * impurity(left, criterion) + f64::from(nr) * impurity(right, criterion)
}

pub const LEAF: usize = usize::MAX;

#[derive(Clone, Debug)]
pub struct Node {
    /// `LEAF` for a leaf
    pub feature: usize,
    /// go left when x[feature] <= threshold
    pub threshold: f64,
    pub left: usize,
    pub right: usize,
    pub counts: Vec<u32>,
    pub depth: usize,
}

#[derive(Clone, Debug, Default)]
pub struct Tree {
    pub nodes: Vec<Node>,
}

impl Tree {
    pub fn predict(&self, row: &[f32]) -> u8 {
        let mut k = 0;
        while self.nodes[k].feature != LEAF {
            let node = &self.nodes[k];
            k = if f64::from(row[node.feature]) <= node.threshold {
                node.left
            } else {
                node.right
            };
        }
        // the first class among equal counts, as numpy's argmax
        let counts = &self.nodes[k].counts;
        let mut best = 0;
        for (c, &v) in counts.iter().enumerate() {
            if v > counts[best] {
                best = c;
            }
        }
        best as u8
    }

    pub fn n_leaves(&self) -> usize {
        self.nodes.iter().filter(|n| n.feature == LEAF).count()
    }

    pub fn depth(&self) -> usize {
        self.nodes.iter().map(|n| n.depth).max().unwrap_or(0)
    }

    pub fn accuracy(&self, d: &Data) -> f64 {
        let right = (0..d.len())
            .filter(|&i| self.predict(d.row(i)) == d.y[i])
            .count();
        right as f64 / d.len() as f64
    }

    fn push_leaf(&mut self, counts: Vec<u32>, depth: usize) -> usize {
        self.nodes.push(Node {
            feature: LEAF,
            threshold: f64::NAN,
            left: LEAF,
            right: LEAF,
            counts,
            depth,
        });
        self.nodes.len() - 1
    }
}

fn class_counts(d: &Data, idx: &[u32]) -> Vec<u32> {
    let mut counts = vec![0u32; d.n_classes];
    for &i in idx {
        counts[d.y[i as usize] as usize] += 1;
    }
    counts
}

fn stop(counts: &[u32], m: usize, depth: usize, p: &Params) -> bool {
    let pure = counts.iter().filter(|&&c| c > 0).count() <= 1;
    pure || p.max_depth == Some(depth) || m < 2 * p.min_samples_leaf
}

/// Move the rows that go left to the front of `idx`; returns how many there are.
fn partition(idx: &mut [u32], goes_left: impl Fn(usize) -> bool) -> usize {
    let mut k = 0;
    for t in 0..idx.len() {
        if goes_left(idx[t] as usize) {
            idx.swap(k, t);
            k += 1;
        }
    }
    k
}

/// Exact CART: in every node, sort the node's values of every feature and try every
/// threshold between two different consecutive values. Ties go to the first feature.
pub fn fit_exact(d: &Data, p: &Params) -> Tree {
    let mut tree = Tree::default();
    let mut idx: Vec<u32> = (0..d.len() as u32).collect();
    let mut buf = Vec::with_capacity(d.len());
    grow_exact(d, p, &mut idx, 0, &mut tree, &mut buf);
    tree
}

fn grow_exact(
    d: &Data,
    p: &Params,
    idx: &mut [u32],
    depth: usize,
    tree: &mut Tree,
    buf: &mut Vec<(f32, u8)>,
) -> usize {
    let counts = class_counts(d, idx);
    let m = idx.len();
    let id = tree.push_leaf(counts.clone(), depth);
    if stop(&counts, m, depth, p) {
        return id;
    }
    let (mut best_cost, mut best_feature, mut best_threshold) = (f64::INFINITY, LEAF, 0.0);
    let mut left = vec![0u32; d.n_classes];
    let mut right = vec![0u32; d.n_classes];
    for j in 0..d.dim {
        buf.clear();
        buf.extend(idx.iter().map(|&i| (d.get(i as usize, j), d.y[i as usize])));
        buf.sort_unstable_by(|a, b| a.0.total_cmp(&b.0));
        left.fill(0);
        right.copy_from_slice(&counts);
        for k in 0..m - 1 {
            let c = buf[k].1 as usize;
            left[c] += 1;
            right[c] -= 1;
            let (nl, nr) = (k + 1, m - k - 1);
            if buf[k + 1].0 <= buf[k].0 || nl < p.min_samples_leaf || nr < p.min_samples_leaf {
                continue;
            }
            let cost = split_cost(&left, &right, p.criterion);
            if cost < best_cost {
                best_cost = cost;
                best_feature = j;
                best_threshold = f64::from(buf[k].0) / 2.0 + f64::from(buf[k + 1].0) / 2.0;
            }
        }
    }
    if best_feature == LEAF {
        return id;
    }
    let n_left = partition(idx, |i| f64::from(d.get(i, best_feature)) <= best_threshold);
    let (l, r) = idx.split_at_mut(n_left);
    let left_id = grow_exact(d, p, l, depth + 1, tree, buf);
    let right_id = grow_exact(d, p, r, depth + 1, tree, buf);
    let node = &mut tree.nodes[id];
    (node.feature, node.threshold, node.left, node.right) =
        (best_feature, best_threshold, left_id, right_id);
    id
}

/// Every feature mapped to at most `max_bins` bins. `edges[j][b]` is the largest value in bin
/// b of feature j, so the split "bin <= b" is the split "x <= edges[j][b]".
pub struct Binned {
    pub codes: Vec<u8>, // feature by feature: codes[j * n + i]
    pub edges: Vec<Vec<f32>>,
    pub n_bins: usize,
}

/// Bin edges from the sorted values: midpoints between distinct values when there are at
/// most `max_bins` of them, otherwise quantiles.
pub fn bin(d: &Data, max_bins: usize) -> Binned {
    assert!((2..=256).contains(&max_bins));
    let n = d.len();
    let mut codes = vec![0u8; n * d.dim];
    let mut edges = Vec::with_capacity(d.dim);
    let mut col: Vec<f32> = Vec::with_capacity(n);
    for j in 0..d.dim {
        col.clear();
        col.extend((0..n).map(|i| d.get(i, j)));
        col.sort_unstable_by(f32::total_cmp);
        let mut distinct = col.clone();
        distinct.dedup();
        let mut e: Vec<f32> = if distinct.len() <= max_bins {
            distinct
                .windows(2)
                .map(|w| w[0] / 2.0 + w[1] / 2.0)
                .collect()
        } else {
            (1..max_bins)
                .map(|b| col[b * (n - 1) / max_bins])
                .collect::<Vec<_>>()
        };
        e.dedup();
        for i in 0..n {
            let v = d.get(i, j);
            codes[j * n + i] = e.partition_point(|&edge| edge < v) as u8;
        }
        edges.push(e);
    }
    Binned {
        codes,
        edges,
        n_bins: max_bins,
    }
}

/// CART on binned features: one histogram of class counts per feature and bin in every
/// node. The larger child's histogram is the parent's minus the smaller child's.
pub fn fit_histogram(d: &Data, b: &Binned, p: &Params) -> Tree {
    let mut tree = Tree::default();
    let mut idx: Vec<u32> = (0..d.len() as u32).collect();
    let hist = histogram(d, b, &idx);
    grow_hist(d, b, p, &mut idx, hist, 0, &mut tree);
    tree
}

fn histogram(d: &Data, b: &Binned, idx: &[u32]) -> Vec<u32> {
    let (n, k) = (d.len(), d.n_classes);
    let mut h = vec![0u32; d.dim * b.n_bins * k];
    for j in 0..d.dim {
        let codes = &b.codes[j * n..(j + 1) * n];
        let hj = &mut h[j * b.n_bins * k..(j + 1) * b.n_bins * k];
        for &i in idx {
            let i = i as usize;
            hj[codes[i] as usize * k + d.y[i] as usize] += 1;
        }
    }
    h
}

fn grow_hist(
    d: &Data,
    b: &Binned,
    p: &Params,
    idx: &mut [u32],
    hist: Vec<u32>,
    depth: usize,
    tree: &mut Tree,
) -> usize {
    let k = d.n_classes;
    let counts: Vec<u32> =
        hist[..b.n_bins * k]
            .chunks_exact(k)
            .fold(vec![0u32; k], |mut acc, bin| {
                acc.iter_mut().zip(bin).for_each(|(a, v)| *a += v);
                acc
            });
    let m = idx.len();
    let id = tree.push_leaf(counts.clone(), depth);
    if stop(&counts, m, depth, p) {
        return id;
    }
    let (mut best_cost, mut best_feature, mut best_bin) = (f64::INFINITY, LEAF, 0);
    let mut left = vec![0u32; k];
    let mut right = vec![0u32; k];
    for j in 0..d.dim {
        left.fill(0);
        right.copy_from_slice(&counts);
        let mut nl = 0;
        let n_edges = b.edges[j].len(); // bins 0..=n_edges are in use
        for bin in 0..n_edges {
            let h = &hist[(j * b.n_bins + bin) * k..(j * b.n_bins + bin + 1) * k];
            let in_bin: u32 = h.iter().sum();
            if in_bin == 0 {
                continue; // the same partition as the previous bin
            }
            for c in 0..k {
                left[c] += h[c];
                right[c] -= h[c];
            }
            nl += in_bin as usize;
            if nl < p.min_samples_leaf || m - nl < p.min_samples_leaf {
                continue;
            }
            if nl == m {
                break;
            }
            let cost = split_cost(&left, &right, p.criterion);
            if cost < best_cost {
                (best_cost, best_feature, best_bin) = (cost, j, bin);
            }
        }
    }
    if best_feature == LEAF {
        return id;
    }
    let n = d.len();
    let codes = &b.codes[best_feature * n..(best_feature + 1) * n];
    let n_left = partition(idx, |i| codes[i] as usize <= best_bin);
    let (l, r) = idx.split_at_mut(n_left);
    // histogram the smaller child; the larger one is the difference
    let (small, large_is_left) = if l.len() <= r.len() {
        (histogram(d, b, l), false)
    } else {
        (histogram(d, b, r), true)
    };
    let large: Vec<u32> = hist.iter().zip(&small).map(|(a, s)| a - s).collect();
    let (hl, hr) = if large_is_left {
        (large, small)
    } else {
        (small, large)
    };
    let left_id = grow_hist(d, b, p, l, hl, depth + 1, tree);
    let right_id = grow_hist(d, b, p, r, hr, depth + 1, tree);
    let threshold = f64::from(b.edges[best_feature][best_bin]);
    let node = &mut tree.nodes[id];
    (node.feature, node.threshold, node.left, node.right) =
        (best_feature, threshold, left_id, right_id);
    id
}

#[cfg(test)]
mod tests {
    use super::*;

    /// SplitMix64 for test data.
    fn rng(seed: &mut u64) -> u64 {
        *seed = seed.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = *seed;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    fn students() -> Data {
        let rows: [(f32, f32, u8); 14] = [
            (1.0, 6.0, 0),
            (2.0, 8.0, 0),
            (2.0, 4.0, 0),
            (3.0, 7.0, 0),
            (4.0, 5.0, 0),
            (4.0, 9.0, 1),
            (5.0, 8.0, 1),
            (6.0, 4.0, 0),
            (6.0, 7.0, 1),
            (7.0, 6.0, 1),
            (8.0, 5.0, 0),
            (9.0, 8.0, 1),
            (9.0, 5.0, 1),
            (1.0, 9.0, 0),
        ];
        let x = rows.iter().flat_map(|r| [r.0, r.1]).collect();
        Data::new(x, 2, rows.iter().map(|r| r.2).collect())
    }

    #[test]
    fn the_worked_example_comes_out_as_by_hand() {
        let tree = fit_exact(&students(), &Params::default());
        let root = &tree.nodes[0];
        assert_eq!((root.feature, root.threshold), (0, 3.5));
        assert_eq!((tree.n_leaves(), tree.depth()), (4, 3));
        assert_eq!(tree.accuracy(&students()), 1.0);
    }

    #[test]
    fn the_sorted_scan_finds_the_brute_force_best_split() {
        let mut seed = 7;
        for _ in 0..50 {
            let n = 30;
            // small integer features, so that there are many ties
            let x: Vec<f32> = (0..n * 3).map(|_| (rng(&mut seed) % 5) as f32).collect();
            let y: Vec<u8> = (0..n).map(|_| (rng(&mut seed) % 3) as u8).collect();
            let d = Data::new(x, 3, y);
            let p = Params {
                max_depth: Some(1),
                ..Params::default()
            };
            let tree = fit_exact(&d, &p);
            let mut best = f64::INFINITY;
            for j in 0..3 {
                for t in 0..4 {
                    let (mut l, mut r) = (vec![0u32; d.n_classes], vec![0u32; d.n_classes]);
                    for i in 0..n {
                        if d.get(i, j) <= t as f32 + 0.5 {
                            l[d.y[i] as usize] += 1;
                        } else {
                            r[d.y[i] as usize] += 1;
                        }
                    }
                    if l.iter().sum::<u32>() > 0 && r.iter().sum::<u32>() > 0 {
                        best = best.min(split_cost(&l, &r, Criterion::Gini));
                    }
                }
            }
            if tree.nodes.len() > 1 {
                let (l, r) = (&tree.nodes[1].counts, &tree.nodes[2].counts);
                assert!((split_cost(l, r, Criterion::Gini) - best).abs() < 1e-12);
            }
        }
    }

    #[test]
    fn a_fully_grown_tree_fits_distinct_points_exactly() {
        let mut seed = 11;
        let n = 500;
        let x: Vec<f32> = (0..n * 4)
            .map(|_| (rng(&mut seed) >> 40) as f32 / (1u64 << 24) as f32)
            .collect();
        let y: Vec<u8> = (0..n).map(|_| (rng(&mut seed) % 2) as u8).collect();
        let d = Data::new(x, 4, y);
        for criterion in [Criterion::Gini, Criterion::Entropy] {
            let p = Params {
                criterion,
                ..Params::default()
            };
            assert_eq!(fit_exact(&d, &p).accuracy(&d), 1.0);
        }
    }

    #[test]
    fn histograms_with_a_bin_per_value_give_the_exact_partitions() {
        let mut seed = 3;
        let n = 400;
        let x: Vec<f32> = (0..n * 3).map(|_| (rng(&mut seed) % 40) as f32).collect();
        let y: Vec<u8> = (0..n)
            .map(|i| u8::from(x[3 * i] + x[3 * i + 1] > 40.0))
            .collect();
        let d = Data::new(x, 3, y);
        let b = bin(&d, 256);
        let p = Params {
            max_depth: Some(6),
            ..Params::default()
        };
        let (exact, hist) = (fit_exact(&d, &p), fit_histogram(&d, &b, &p));
        assert_eq!(exact.nodes.len(), hist.nodes.len());
        for (a, h) in exact.nodes.iter().zip(&hist.nodes) {
            assert_eq!((a.feature, &a.counts), (h.feature, &h.counts));
        }
    }

    #[test]
    fn depth_and_leaf_size_limits_hold() {
        let mut seed = 5;
        let n = 2000;
        let x: Vec<f32> = (0..n * 5).map(|_| (rng(&mut seed) % 1000) as f32).collect();
        let y: Vec<u8> = (0..n).map(|_| (rng(&mut seed) % 2) as u8).collect();
        let d = Data::new(x, 5, y);
        let p = Params {
            criterion: Criterion::Entropy,
            max_depth: Some(4),
            min_samples_leaf: 30,
        };
        for tree in [fit_exact(&d, &p), fit_histogram(&d, &bin(&d, 64), &p)] {
            assert!(tree.depth() <= 4);
            for node in tree.nodes.iter().filter(|n| n.feature == LEAF) {
                assert!(node.counts.iter().sum::<u32>() >= 30);
            }
        }
    }

    #[test]
    fn impurities_match_their_definitions() {
        assert!((impurity(&[6, 2, 0], Criterion::Gini) - 0.375).abs() < 1e-15);
        assert!((impurity(&[4, 4], Criterion::Entropy) - 1.0).abs() < 1e-15);
        assert_eq!(impurity(&[5, 0], Criterion::Entropy), 0.0);
    }
}

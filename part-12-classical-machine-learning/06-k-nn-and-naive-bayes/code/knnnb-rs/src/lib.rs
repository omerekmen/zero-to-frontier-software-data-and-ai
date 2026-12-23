//! k-nearest neighbours and naive Bayes from scratch: brute-force and k-d tree search,
//! majority voting, and Gaussian and multinomial naive Bayes computed in log space.

use std::cmp::Ordering;
use std::collections::BinaryHeap;

/// SplitMix64, a small and fast 64-bit generator (Steele, Lea and Flood, 2014).
pub struct SplitMix64(pub u64);

impl SplitMix64 {
    pub fn next_u64(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// Uniform on [0, 1) with 53 random bits.
    pub fn next_f64(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 * (1.0 / (1u64 << 53) as f64)
    }

    /// Standard normal by the Box-Muller transform.
    pub fn next_gaussian(&mut self) -> f64 {
        let u = 1.0 - self.next_f64(); // in (0, 1], so the log is finite
        let v = self.next_f64();
        (-2.0 * u.ln()).sqrt() * (2.0 * std::f64::consts::PI * v).cos()
    }
}

/// A candidate neighbour. Ordered by squared distance, then by index, so that ties are
/// broken the same way by every search method.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Neighbour {
    pub dist2: f64,
    pub index: usize,
}

impl Eq for Neighbour {}

impl Ord for Neighbour {
    fn cmp(&self, other: &Self) -> Ordering {
        self.dist2
            .total_cmp(&other.dist2)
            .then(self.index.cmp(&other.index))
    }
}

impl PartialOrd for Neighbour {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

/// Squared Euclidean distance, summed left to right. The compiler may not reorder a
/// floating-point sum, so this loop runs one addition at a time.
pub fn sq_dist_scalar(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| (x - y) * (x - y)).sum()
}

/// Squared Euclidean distance with eight independent partial sums, which the compiler
/// turns into vector instructions. The result can differ from `sq_dist_scalar` in the
/// last bits, because the additions happen in a different order.
pub fn sq_dist(a: &[f64], b: &[f64]) -> f64 {
    let (ca, ra) = a.as_chunks::<8>();
    let (cb, rb) = b.as_chunks::<8>();
    let mut acc = [0.0f64; 8];
    for (x, y) in ca.iter().zip(cb) {
        for lane in 0..8 {
            let d = x[lane] - y[lane];
            acc[lane] += d * d;
        }
    }
    let mut total: f64 = acc.iter().sum();
    for (x, y) in ra.iter().zip(rb) {
        total += (x - y) * (x - y);
    }
    total
}

/// The k best neighbours seen so far, in a max-heap whose top is the current k-th best.
pub struct TopK {
    k: usize,
    heap: BinaryHeap<Neighbour>,
}

impl TopK {
    pub fn new(k: usize) -> Self {
        Self {
            k,
            heap: BinaryHeap::with_capacity(k + 1),
        }
    }

    /// The distance a new point must beat: infinite until k points have been seen.
    pub fn worst(&self) -> f64 {
        match self.heap.peek() {
            Some(top) if self.heap.len() == self.k => top.dist2,
            _ => f64::INFINITY,
        }
    }

    pub fn push(&mut self, n: Neighbour) {
        if self.heap.len() < self.k {
            self.heap.push(n);
        } else if let Some(mut top) = self.heap.peek_mut()
            && n < *top
        {
            *top = n; // replaces the worst and restores the heap when dropped
        }
    }

    pub fn into_sorted(self) -> Vec<Neighbour> {
        self.heap.into_sorted_vec()
    }
}

/// Exact k-NN by scanning every point; `data` holds the points row by row.
pub fn brute_knn(data: &[f64], dim: usize, query: &[f64], k: usize) -> Vec<Neighbour> {
    brute_knn_with(data, dim, query, k, sq_dist)
}

/// Brute force with a chosen distance function.
pub fn brute_knn_with(
    data: &[f64],
    dim: usize,
    query: &[f64],
    k: usize,
    dist: fn(&[f64], &[f64]) -> f64,
) -> Vec<Neighbour> {
    let mut top = TopK::new(k);
    for (index, p) in data.chunks_exact(dim).enumerate() {
        let dist2 = dist(p, query);
        if dist2 <= top.worst() {
            top.push(Neighbour { dist2, index });
        }
    }
    top.into_sorted()
}

/// Brute force for many queries at once, in tiles: a block of points is loaded into the
/// cache once and compared with a block of queries, instead of streaming every point from
/// memory for every query. Same answers as `brute_knn`, far less memory traffic.
pub fn brute_knn_blocked(
    data: &[f64],
    dim: usize,
    queries: &[f64],
    k: usize,
) -> Vec<Vec<Neighbour>> {
    const QUERY_BLOCK: usize = 32;
    let point_block = (16_384 / dim).max(64); // about 128 KB of points per tile
    let (n, nq) = (data.len() / dim, queries.len() / dim);
    let mut tops: Vec<TopK> = (0..nq).map(|_| TopK::new(k)).collect();
    for q0 in (0..nq).step_by(QUERY_BLOCK) {
        let q1 = (q0 + QUERY_BLOCK).min(nq);
        for p0 in (0..n).step_by(point_block) {
            let p1 = (p0 + point_block).min(n);
            for (qi, top) in tops.iter_mut().enumerate().take(q1).skip(q0) {
                let q = &queries[qi * dim..(qi + 1) * dim];
                for index in p0..p1 {
                    let dist2 = sq_dist(&data[index * dim..(index + 1) * dim], q);
                    if dist2 <= top.worst() {
                        top.push(Neighbour { dist2, index });
                    }
                }
            }
        }
    }
    tops.into_iter().map(TopK::into_sorted).collect()
}

enum Node {
    Leaf {
        start: usize,
        end: usize,
    },
    Split {
        axis: usize,
        value: f64,
        left: usize,
        right: usize,
    },
}

/// A k-d tree (Bentley, 1975): split at the median of the widest coordinate until a cell
/// holds at most `leaf_size` points. Points are stored in leaf order for cache locality.
pub struct KdTree {
    dim: usize,
    data: Vec<f64>,
    ids: Vec<usize>,
    nodes: Vec<Node>,
}

impl KdTree {
    pub fn build(data: &[f64], dim: usize, leaf_size: usize) -> Self {
        let n = data.len() / dim;
        let mut ids: Vec<usize> = (0..n).collect();
        let mut nodes = Vec::new();
        Self::split(data, dim, leaf_size, &mut ids, 0, n, &mut nodes);
        let mut ordered = Vec::with_capacity(data.len());
        for &i in &ids {
            ordered.extend_from_slice(&data[i * dim..(i + 1) * dim]);
        }
        Self {
            dim,
            data: ordered,
            ids,
            nodes,
        }
    }

    fn split(
        data: &[f64],
        dim: usize,
        leaf_size: usize,
        ids: &mut [usize],
        start: usize,
        end: usize,
        nodes: &mut Vec<Node>,
    ) -> usize {
        let me = nodes.len();
        if end - start <= leaf_size {
            nodes.push(Node::Leaf { start, end });
            return me;
        }
        let coord = |i: usize, a: usize| data[i * dim + a];
        let mut axis = 0;
        let mut widest = f64::NEG_INFINITY;
        for a in 0..dim {
            let (mut lo, mut hi) = (f64::INFINITY, f64::NEG_INFINITY);
            for &i in &ids[start..end] {
                lo = lo.min(coord(i, a));
                hi = hi.max(coord(i, a));
            }
            if hi - lo > widest {
                widest = hi - lo;
                axis = a;
            }
        }
        let mid = start + (end - start) / 2;
        ids[start..end].select_nth_unstable_by(mid - start, |&i, &j| {
            coord(i, axis).total_cmp(&coord(j, axis))
        });
        let value = coord(ids[mid], axis);
        nodes.push(Node::Leaf { start, end }); // placeholder, replaced below
        let left = Self::split(data, dim, leaf_size, ids, start, mid, nodes);
        let right = Self::split(data, dim, leaf_size, ids, mid, end, nodes);
        nodes[me] = Node::Split {
            axis,
            value,
            left,
            right,
        };
        me
    }

    pub fn knn(&self, query: &[f64], k: usize) -> Vec<Neighbour> {
        let mut top = TopK::new(k);
        self.search(0, query, &mut top);
        top.into_sorted()
    }

    fn search(&self, node: usize, q: &[f64], top: &mut TopK) {
        match self.nodes[node] {
            Node::Leaf { start, end } => {
                for i in start..end {
                    let p = &self.data[i * self.dim..(i + 1) * self.dim];
                    let dist2 = sq_dist(p, q);
                    if dist2 <= top.worst() {
                        top.push(Neighbour {
                            dist2,
                            index: self.ids[i],
                        });
                    }
                }
            }
            Node::Split {
                axis,
                value,
                left,
                right,
            } => {
                let diff = q[axis] - value;
                let (near, far) = if diff < 0.0 {
                    (left, right)
                } else {
                    (right, left)
                };
                self.search(near, q, top);
                // the far side can only help if the splitting plane is within the k-th distance
                if diff * diff <= top.worst() {
                    self.search(far, q, top);
                }
            }
        }
    }
}

/// Majority vote among the neighbours; a tie goes to the smallest label, as in scikit-learn.
pub fn vote(labels: &[usize], neighbours: &[Neighbour], n_classes: usize) -> usize {
    let mut counts = vec![0usize; n_classes];
    for n in neighbours {
        counts[labels[n.index]] += 1;
    }
    let mut best = 0;
    for c in 1..n_classes {
        if counts[c] > counts[best] {
            best = c;
        }
    }
    best
}

/// log(sum(exp(v))) without overflow or underflow.
pub fn logsumexp(v: &[f64]) -> f64 {
    let m = v.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    if m == f64::NEG_INFINITY {
        return m;
    }
    m + v.iter().map(|x| (x - m).exp()).sum::<f64>().ln()
}

fn argmax(v: &[f64]) -> usize {
    let mut best = 0;
    for (i, x) in v.iter().enumerate() {
        if *x > v[best] {
            best = i;
        }
    }
    best
}

fn log_priors(y: &[usize], n_classes: usize) -> Vec<f64> {
    let mut counts = vec![0usize; n_classes];
    for &c in y {
        counts[c] += 1;
    }
    counts
        .iter()
        .map(|&c| (c as f64 / y.len() as f64).ln())
        .collect()
}

/// Gaussian naive Bayes: one mean and one variance per class and feature.
pub struct GaussianNb {
    pub dim: usize,
    pub log_prior: Vec<f64>,
    pub mean: Vec<f64>,
    pub var: Vec<f64>,
}

impl GaussianNb {
    /// `var_smoothing` times the largest feature variance is added to every variance,
    /// as scikit-learn does, so that a constant feature cannot give a zero variance.
    pub fn fit(x: &[f64], dim: usize, y: &[usize], n_classes: usize, var_smoothing: f64) -> Self {
        let n = y.len();
        let mut eps: f64 = 0.0;
        for j in 0..dim {
            let m = (0..n).map(|i| x[i * dim + j]).sum::<f64>() / n as f64;
            let v = (0..n).map(|i| (x[i * dim + j] - m).powi(2)).sum::<f64>() / n as f64;
            eps = eps.max(v);
        }
        eps *= var_smoothing;
        let mut mean = vec![0.0; n_classes * dim];
        let mut var = vec![0.0; n_classes * dim];
        let mut count = vec![0usize; n_classes];
        for (i, &c) in y.iter().enumerate() {
            count[c] += 1;
            for j in 0..dim {
                mean[c * dim + j] += x[i * dim + j];
            }
        }
        for c in 0..n_classes {
            for j in 0..dim {
                mean[c * dim + j] /= count[c] as f64;
            }
        }
        for (i, &c) in y.iter().enumerate() {
            for j in 0..dim {
                var[c * dim + j] += (x[i * dim + j] - mean[c * dim + j]).powi(2);
            }
        }
        for c in 0..n_classes {
            for j in 0..dim {
                var[c * dim + j] = var[c * dim + j] / count[c] as f64 + eps;
            }
        }
        Self {
            dim,
            log_prior: log_priors(y, n_classes),
            mean,
            var,
        }
    }

    pub fn joint_log_likelihood(&self, q: &[f64]) -> Vec<f64> {
        let tau = 2.0 * std::f64::consts::PI;
        (0..self.log_prior.len())
            .map(|c| {
                let m = &self.mean[c * self.dim..(c + 1) * self.dim];
                let v = &self.var[c * self.dim..(c + 1) * self.dim];
                let mut ll = self.log_prior[c];
                for j in 0..self.dim {
                    ll -= 0.5 * (tau * v[j]).ln() + 0.5 * (q[j] - m[j]).powi(2) / v[j];
                }
                ll
            })
            .collect()
    }

    pub fn predict_log_proba(&self, q: &[f64]) -> Vec<f64> {
        let jll = self.joint_log_likelihood(q);
        let z = logsumexp(&jll);
        jll.iter().map(|v| v - z).collect()
    }

    pub fn predict(&self, q: &[f64]) -> usize {
        argmax(&self.joint_log_likelihood(q))
    }
}

/// Multinomial naive Bayes for counts, with additive (Laplace or Lidstone) smoothing.
pub struct MultinomialNb {
    pub dim: usize,
    pub log_prior: Vec<f64>,
    pub log_p: Vec<f64>,
}

impl MultinomialNb {
    pub fn fit(x: &[f64], dim: usize, y: &[usize], n_classes: usize, alpha: f64) -> Self {
        let mut counts = vec![alpha; n_classes * dim];
        for (i, &c) in y.iter().enumerate() {
            for j in 0..dim {
                counts[c * dim + j] += x[i * dim + j];
            }
        }
        let mut log_p = vec![0.0; n_classes * dim];
        for c in 0..n_classes {
            let row = &counts[c * dim..(c + 1) * dim];
            let total: f64 = row.iter().sum();
            for j in 0..dim {
                log_p[c * dim + j] = (row[j] / total).ln();
            }
        }
        Self {
            dim,
            log_prior: log_priors(y, n_classes),
            log_p,
        }
    }

    pub fn joint_log_likelihood(&self, q: &[f64]) -> Vec<f64> {
        (0..self.log_prior.len())
            .map(|c| {
                let lp = &self.log_p[c * self.dim..(c + 1) * self.dim];
                self.log_prior[c] + q.iter().zip(lp).map(|(x, l)| x * l).sum::<f64>()
            })
            .collect()
    }

    pub fn predict_log_proba(&self, q: &[f64]) -> Vec<f64> {
        let jll = self.joint_log_likelihood(q);
        let z = logsumexp(&jll);
        jll.iter().map(|v| v - z).collect()
    }

    pub fn predict(&self, q: &[f64]) -> usize {
        argmax(&self.joint_log_likelihood(q))
    }
}

/// Subtract each column's mean and divide by its (population) standard deviation.
pub fn standardize(x: &[f64], dim: usize) -> (Vec<f64>, Vec<f64>, Vec<f64>) {
    let n = x.len() / dim;
    let mut mean = vec![0.0; dim];
    let mut sd = vec![0.0; dim];
    for j in 0..dim {
        mean[j] = (0..n).map(|i| x[i * dim + j]).sum::<f64>() / n as f64;
        sd[j] = ((0..n)
            .map(|i| (x[i * dim + j] - mean[j]).powi(2))
            .sum::<f64>()
            / n as f64)
            .sqrt();
    }
    let z = x
        .iter()
        .enumerate()
        .map(|(i, v)| (v - mean[i % dim]) / sd[i % dim])
        .collect();
    (z, mean, sd)
}

#[cfg(test)]
mod tests {
    use super::*;

    // The worked example: six fruits (width cm, weight g); labels 0 apple, 1 pear.
    const FRUIT: [f64; 12] = [
        7.0, 150.0, 7.4, 170.0, 6.8, 140.0, 6.0, 175.0, 6.2, 190.0, 5.8, 165.0,
    ];
    const LABELS: [usize; 6] = [0, 0, 0, 1, 1, 1];
    const QUERY: [f64; 2] = [6.9, 168.0];

    #[test]
    fn scaling_changes_the_three_nearest_neighbours() {
        let raw = brute_knn(&FRUIT, 2, &QUERY, 3);
        assert_eq!(vote(&LABELS, &raw, 2), 1); // pear on raw features
        let (z, mean, sd) = standardize(&FRUIT, 2);
        let q: Vec<f64> = (0..2).map(|j| (QUERY[j] - mean[j]) / sd[j]).collect();
        let scaled = brute_knn(&z, 2, &q, 3);
        assert_eq!(vote(&LABELS, &scaled, 2), 0); // apple once standardized
        assert_eq!(scaled[0].index, 1); // A2 is nearest both times
        assert_eq!(raw[0].index, 1);
    }

    #[test]
    fn gaussian_nb_matches_the_hand_calculation() {
        let g = GaussianNb::fit(&FRUIT, 2, &LABELS, 2, 0.0);
        let jll = g.joint_log_likelihood(&QUERY);
        assert!((jll[0] - -4.5806).abs() < 5e-5, "{}", jll[0]);
        assert!((jll[1] - -18.5918).abs() < 5e-5, "{}", jll[1]);
        let p = g.predict_log_proba(&QUERY);
        assert!((p[0].exp() + p[1].exp() - 1.0).abs() < 1e-12);
        assert_eq!(g.predict(&QUERY), 0);
    }

    #[test]
    fn multinomial_nb_matches_the_exact_fractions() {
        // vocabulary: free lunch meeting money now prize tomorrow win
        let x = [
            0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 1.0, // win money now
            2.0, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0, // free money free prize
            0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0, // lunch tomorrow now
            0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, // meeting tomorrow
            1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, // free lunch meeting
        ];
        let y = [0, 0, 1, 1, 1]; // 0 spam, 1 ham
        let m = MultinomialNb::fit(&x, 8, &y, 2, 1.0);
        let q = [1.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0]; // free money now
        let p_spam = m.predict_log_proba(&q)[0].exp();
        let (s, h) = (4.0 / 1875.0, 3.0 / 5120.0);
        assert!((p_spam - s / (s + h)).abs() < 1e-12);
    }

    #[test]
    fn kd_tree_finds_exactly_what_brute_force_finds() {
        let mut rng = SplitMix64(7);
        for dim in [1, 2, 3, 5, 10] {
            // coordinates rounded to one decimal: many exact distance ties
            let data: Vec<f64> = (0..2000 * dim)
                .map(|_| (rng.next_f64() * 10.0).round() / 10.0)
                .collect();
            let tree = KdTree::build(&data, dim, 16);
            for _ in 0..50 {
                let q: Vec<f64> = (0..dim).map(|_| rng.next_f64()).collect();
                for k in [1, 5, 16] {
                    assert_eq!(tree.knn(&q, k), brute_knn(&data, dim, &q, k));
                }
            }
        }
    }

    #[test]
    fn blocked_brute_force_gives_the_same_answers() {
        let mut rng = SplitMix64(11);
        for dim in [2, 9, 64] {
            let data: Vec<f64> = (0..3000 * dim).map(|_| rng.next_f64()).collect();
            let queries: Vec<f64> = (0..70 * dim).map(|_| rng.next_f64()).collect();
            let blocked = brute_knn_blocked(&data, dim, &queries, 7);
            for (q, got) in queries.chunks_exact(dim).zip(&blocked) {
                assert_eq!(*got, brute_knn(&data, dim, q, 7));
            }
        }
    }

    #[test]
    fn top_k_keeps_the_k_smallest_in_order() {
        let mut top = TopK::new(3);
        for (index, d) in [5.0, 1.0, 4.0, 2.0, 3.0, 0.5].into_iter().enumerate() {
            top.push(Neighbour { dist2: d, index });
        }
        let got: Vec<f64> = top.into_sorted().iter().map(|n| n.dist2).collect();
        assert_eq!(got, vec![0.5, 1.0, 2.0]);
    }

    #[test]
    fn a_tied_vote_goes_to_the_smallest_label() {
        let labels = [2, 1, 1, 2];
        let neigh: Vec<Neighbour> = (0..4)
            .map(|i| Neighbour {
                dist2: i as f64,
                index: i,
            })
            .collect();
        assert_eq!(vote(&labels, &neigh, 3), 1);
    }

    #[test]
    fn both_distance_functions_agree_to_rounding() {
        let mut rng = SplitMix64(3);
        for dim in [1, 7, 8, 9, 64, 100] {
            let a: Vec<f64> = (0..dim).map(|_| rng.next_f64()).collect();
            let b: Vec<f64> = (0..dim).map(|_| rng.next_f64()).collect();
            let (s, v) = (sq_dist_scalar(&a, &b), sq_dist(&a, &b));
            assert!((s - v).abs() <= 1e-14 * s.max(1.0), "{dim}: {s} {v}");
        }
    }

    #[test]
    fn logsumexp_survives_where_exp_underflows() {
        let v = [-1000.0, -1001.0];
        assert_eq!(v.iter().map(|x: &f64| x.exp()).sum::<f64>(), 0.0);
        let z = logsumexp(&v);
        assert!((z - (-1000.0 + (1.0 + (-1.0f64).exp()).ln())).abs() < 1e-12);
    }
}

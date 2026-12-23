//! Gradient boosting with second-order gains (Chen and Guestrin, 2016) on histograms: each
//! feature is cut into at most 255 bins once, a node's histogram holds the sums of the
//! gradients and curvatures in every bin, and the larger child's histogram is the parent's
//! minus the smaller child's. Missing values (NaN) go to the side that gains more.

use crate::{Matrix, Tree, add_predictions, between};
use std::ops::{Add, Range, Sub};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Loss {
    Squared,
    Logistic,
}

impl Loss {
    /// The best constant margin.
    fn start(self, y: &[f32]) -> f32 {
        let mean = y.iter().map(|&v| f64::from(v)).sum::<f64>() / y.len() as f64;
        match self {
            Loss::Squared => mean as f32,
            Loss::Logistic => (mean / (1.0 - mean)).ln() as f32,
        }
    }

    /// The gradient and the curvature of the loss at margin f.
    fn derivatives(self, y: f32, f: f32) -> (f32, f32) {
        match self {
            Loss::Squared => (f - y, 1.0),
            Loss::Logistic => {
                let p = 1.0 / (1.0 + (-f).exp());
                (p - y, (p * (1.0 - p)).max(1e-16))
            }
        }
    }
}

#[derive(Clone, Copy, Debug)]
pub struct Params {
    pub loss: Loss,
    pub trees: usize,
    pub learning_rate: f32,
    pub max_depth: usize,
    pub lambda: f64,
    pub gamma: f64,
    pub min_child_weight: f64,
    /// the starting margin; `None` for the best constant
    pub start: Option<f32>,
}

const MISSING: usize = 255;
const WIDTH: usize = 256;
const SAMPLE: usize = 200_000;

/// The training matrix as one byte per value, feature by feature.
pub struct Bins {
    rows: usize,
    codes: Vec<u8>,
    columns: Vec<Column>,
}

struct Column {
    /// the smallest and the largest sampled value of every bin
    ranges: Vec<(f32, f32)>,
    has_missing: bool,
}

impl Bins {
    /// One bin per value if a feature has at most 255, else bins with about equally many
    /// values, both judged on an evenly spaced sample of at most 200,000 rows.
    pub fn new(x: &Matrix) -> Self {
        let mut codes = vec![MISSING as u8; x.rows * x.cols];
        let mut columns = Vec::with_capacity(x.cols);
        for (j, codes) in codes.chunks_exact_mut(x.rows).enumerate() {
            let step = x.rows.div_ceil(SAMPLE);
            let mut sample: Vec<f32> = x.column(j).iter().step_by(step).copied().collect();
            sample.retain(|v| !v.is_nan());
            sample.sort_unstable_by(f32::total_cmp);
            let distinct = sample.windows(2).filter(|w| w[0] < w[1]).count() + 1;
            let mut bins: Vec<(f32, f32)> = Vec::new();
            let mut rest = &sample[..];
            while let Some(&low) = rest.first() {
                let share = rest.len().div_ceil(MISSING - bins.len());
                let mut n = if distinct <= MISSING { 1 } else { share };
                n += rest[n..].iter().take_while(|&&v| v == rest[n - 1]).count();
                bins.push((low, rest[n - 1]));
                rest = &rest[n..];
            }
            let edges: Vec<f32> = bins.windows(2).map(|w| between(w[0].1, w[1].0)).collect();
            for (code, &v) in codes.iter_mut().zip(x.column(j)) {
                if !v.is_nan() {
                    *code = edges.partition_point(|&edge| edge <= v) as u8;
                }
            }
            columns.push(Column {
                ranges: bins,
                has_missing: codes.contains(&(MISSING as u8)),
            });
        }
        Self {
            rows: x.rows,
            codes,
            columns,
        }
    }
}

/// Sums over a set of rows: gradients, curvatures and the number of rows.
#[derive(Clone, Copy, Debug, Default)]
struct Sums {
    g: f64,
    h: f64,
    n: u32,
}

impl Add for Sums {
    type Output = Self;
    fn add(self, b: Self) -> Self {
        Self {
            g: self.g + b.g,
            h: self.h + b.h,
            n: self.n + b.n,
        }
    }
}

impl Sub for Sums {
    type Output = Self;
    fn sub(self, b: Self) -> Self {
        Self {
            g: self.g - b.g,
            h: self.h - b.h,
            n: self.n - b.n,
        }
    }
}

/// A row with its derivatives, moved along when nodes split so that a node reads its rows
/// from consecutive memory.
#[derive(Clone, Copy)]
struct Row {
    i: u32,
    g: f32,
    h: f32,
}

struct Split {
    feature: usize,
    threshold: f32,
    /// codes below this bin go left
    bin: usize,
    missing_left: bool,
}

/// A leaf that may still split: its rows and their histograms.
struct Open {
    node: usize,
    rows: Range<usize>,
    total: Sums,
    histogram: Vec<Sums>,
}

pub struct Booster {
    pub start: f32,
    pub trees: Vec<Tree>,
}

impl Booster {
    pub fn fit(bins: &Bins, y: &[f32], p: &Params) -> Self {
        assert_eq!(bins.rows, y.len());
        let start = p.start.unwrap_or_else(|| p.loss.start(y));
        let mut margins = vec![start; y.len()];
        let mut rows = Vec::with_capacity(y.len());
        let mut buffer = Vec::with_capacity(y.len());
        let mut trees = Vec::with_capacity(p.trees);
        for _ in 0..p.trees {
            rows.clear();
            rows.extend(margins.iter().zip(y).enumerate().map(|(i, (&f, &y))| {
                let (g, h) = p.loss.derivatives(y, f);
                Row { i: i as u32, g, h }
            }));
            trees.push(grow(bins, &mut rows, &mut buffer, &mut margins, p));
        }
        Self { start, trees }
    }

    /// The prediction for squared error, the log-odds for the logistic loss.
    pub fn margin(&self, row: &[f32]) -> f32 {
        self.trees
            .iter()
            .fold(self.start, |f, tree| f + tree.value(row))
    }

    /// The margins of many rows, stored one after the other.
    pub fn margins(&self, rows: &[f32], cols: usize) -> Vec<f32> {
        let mut out = vec![self.start; rows.len() / cols];
        add_predictions(&self.trees, rows, cols, &mut out);
        out
    }
}

/// Grow one tree level by level and add its predictions to the margins.
fn grow(
    bins: &Bins,
    rows: &mut [Row],
    buffer: &mut Vec<Row>,
    margins: &mut [f32],
    p: &Params,
) -> Tree {
    let mut tree = Tree::single_leaf(0.0);
    let total = rows
        .iter()
        .fold(Sums::default(), |sum, r| sum + row_sums(r));
    let mut level = vec![Open {
        node: 0,
        rows: 0..rows.len(),
        total,
        histogram: histogram(bins, rows),
    }];
    for depth in 0..=p.max_depth {
        let mut next = Vec::new();
        for open in level {
            let split = (depth < p.max_depth)
                .then(|| best_split(bins, &open, p))
                .flatten();
            let Some(split) = split else {
                let weight = -open.total.g / (open.total.h + p.lambda);
                let value = weight as f32 * p.learning_rate;
                tree.nodes[open.node].value = value;
                for row in &rows[open.rows] {
                    margins[row.i as usize] += value;
                }
                continue;
            };
            let codes = &bins.codes[split.feature * bins.rows..][..bins.rows];
            let part = &mut rows[open.rows.clone()];
            let n_left = partition(part, buffer, |row| {
                let code = codes[row.i as usize] as usize;
                code < split.bin || (code == MISSING && split.missing_left)
            });
            let left = tree.split(
                open.node,
                split.feature,
                split.threshold,
                split.missing_left,
            );
            let (a, b) = part.split_at(n_left);
            let small = if a.len() <= b.len() { a } else { b };
            let sums = small
                .iter()
                .fold(Sums::default(), |sum, r| sum + row_sums(r));
            let (mut small_histogram, mut large_histogram) = (Vec::new(), Vec::new());
            if depth + 1 < p.max_depth {
                small_histogram = histogram(bins, small);
                large_histogram = open.histogram;
                for (large, small) in large_histogram.iter_mut().zip(&small_histogram) {
                    *large = *large - *small;
                }
            }
            let mut children = [
                (sums, small_histogram),
                (open.total - sums, large_histogram),
            ];
            if a.len() > b.len() {
                children.reverse();
            }
            let middle = open.rows.start + n_left;
            let ranges = [open.rows.start..middle, middle..open.rows.end];
            for (k, (range, (total, histogram))) in ranges.into_iter().zip(children).enumerate() {
                next.push(Open {
                    node: left + k,
                    rows: range,
                    total,
                    histogram,
                });
            }
        }
        level = next;
    }
    tree
}

fn row_sums(row: &Row) -> Sums {
    Sums {
        g: f64::from(row.g),
        h: f64::from(row.h),
        n: 1,
    }
}

/// `WIDTH` sums for each feature; missing values are counted in bin `MISSING`.
fn histogram(bins: &Bins, rows: &[Row]) -> Vec<Sums> {
    let mut histogram = vec![Sums::default(); bins.columns.len() * WIDTH];
    let codes = bins.codes.chunks_exact(bins.rows);
    for (sums, codes) in histogram.as_chunks_mut::<WIDTH>().0.iter_mut().zip(codes) {
        for row in rows {
            let bin = &mut sums[codes[row.i as usize] as usize];
            bin.g += f64::from(row.g);
            bin.h += f64::from(row.h);
            bin.n += 1;
        }
    }
    histogram
}

/// Move the rows that go left to the front, keeping the order on both sides.
fn partition(rows: &mut [Row], buffer: &mut Vec<Row>, left: impl Fn(&Row) -> bool) -> usize {
    buffer.clear();
    let mut n = 0;
    for t in 0..rows.len() {
        let row = rows[t];
        if left(&row) {
            rows[n] = row;
            n += 1;
        } else {
            buffer.push(row);
        }
    }
    rows[n..].copy_from_slice(buffer);
    n
}

/// Try every split of the node, feature by feature. A column with missing values is scanned
/// from the left with the missing on the right, then from the right with the missing on the
/// left; other columns only from the right. The first of equally good splits wins. This is
/// the order of XGBoost's exact method, and so are the thresholds: midpoints between the
/// nearest values of the node, or a point beyond them all to part missing from present.
fn best_split(bins: &Bins, open: &Open, p: &Params) -> Option<Split> {
    let score = |s: Sums| s.g * s.g / (s.h + p.lambda);
    let parent = score(open.total) as f32;
    let mut least = (2.0 * p.gamma as f32).max(f32::EPSILON * parent);
    let mut best = None;
    for (feature, sums) in open.histogram.as_chunks::<WIDTH>().0.iter().enumerate() {
        let column = &bins.columns[feature];
        let filled: Vec<usize> = (0..column.ranges.len())
            .filter(|&b| sums[b].n > 0)
            .collect();
        let directions: &[bool] = if column.has_missing {
            &[false, true]
        } else {
            &[true]
        };
        for &missing_left in directions {
            let mut scanned = Sums::default();
            for k in 0..filled.len() {
                let k = if missing_left {
                    filled.len() - 1 - k
                } else {
                    k
                };
                scanned = scanned + sums[filled[k]];
                let rest = open.total - scanned;
                // the first bin on the right-hand side, and the threshold below it
                let (bin, threshold) = if missing_left {
                    let low = column.ranges[filled[k]].0;
                    let below = k.checked_sub(1).map(|k| column.ranges[filled[k]].1);
                    let beyond = low - (low.abs() + 1e-6);
                    (filled[k], below.map_or(beyond, |below| between(below, low)))
                } else {
                    let high = column.ranges[filled[k]].1;
                    let above = filled.get(k + 1).map(|&b| column.ranges[b].0);
                    let beyond = high + (high.abs() + 1e-6);
                    (
                        filled[k] + 1,
                        above.map_or(beyond, |above| between(high, above)),
                    )
                };
                if scanned.h.min(rest.h) < p.min_child_weight || rest.n == 0 {
                    continue;
                }
                let gain = (score(scanned) + score(rest) - f64::from(parent)) as f32;
                if gain > least {
                    least = gain;
                    best = Some(Split {
                        feature,
                        threshold,
                        bin,
                        missing_left,
                    });
                }
            }
        }
    }
    best
}

//! Tree ensembles from scratch: random forests grown in parallel (`forest`), and gradient
//! boosting with second-order gains on histograms (`boosting`). This file holds what they
//! share: the training matrix, the tree and a small random number generator.

pub mod boosting;
pub mod forest;

/// Features stored column by column, the order in which trees read them during training.
pub struct Matrix {
    pub rows: usize,
    pub cols: usize,
    values: Vec<f32>,
}

impl Matrix {
    /// From values stored row by row.
    pub fn from_rows(values: &[f32], cols: usize) -> Self {
        assert!(cols > 0 && values.len().is_multiple_of(cols));
        let columns = (0..cols).flat_map(|j| values[j..].iter().step_by(cols).copied());
        Self {
            rows: values.len() / cols,
            cols,
            values: columns.collect(),
        }
    }

    pub fn column(&self, j: usize) -> &[f32] {
        &self.values[j * self.rows..(j + 1) * self.rows]
    }
}

/// An inner node sends a row to node `left` if its value is below the threshold, and to
/// node `left + 1` otherwise. A leaf has `left == 0`, because the root is nobody's child.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Node {
    pub feature: u32,
    pub left: u32,
    pub threshold: f32,
    /// where a missing value (NaN) goes
    pub missing_left: bool,
    /// the prediction, if this is a leaf
    pub value: f32,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Tree {
    pub nodes: Vec<Node>,
}

impl Tree {
    fn single_leaf(value: f32) -> Self {
        let leaf = Node {
            value,
            ..Node::default()
        };
        Self { nodes: vec![leaf] }
    }

    /// Turn leaf k into an inner node with two new leaves; returns the index of the left one.
    fn split(&mut self, k: usize, feature: usize, threshold: f32, missing_left: bool) -> usize {
        let left = self.nodes.len();
        self.nodes.extend([Node::default(); 2]);
        self.nodes[k] = Node {
            feature: feature as u32,
            left: left as u32,
            threshold,
            missing_left,
            value: self.nodes[k].value,
        };
        left
    }

    /// The leaf value for a row whose feature j is `get(j)`.
    fn walk(&self, get: impl Fn(usize) -> f32) -> f32 {
        let mut node = &self.nodes[0];
        while node.left != 0 {
            let v = get(node.feature as usize);
            let goes_left = (v < node.threshold) | (node.missing_left & v.is_nan());
            node = &self.nodes[node.left as usize + usize::from(!goes_left)];
        }
        node.value
    }

    pub fn value(&self, row: &[f32]) -> f32 {
        self.walk(|j| row[j])
    }

    pub fn leaves(&self) -> usize {
        self.nodes.iter().filter(|node| node.left == 0).count()
    }
}

/// Add the trees' predictions for many rows to `out`. Every tree moves a block of rows down
/// one level at a time, so the processor can work on several rows at once instead of
/// waiting for the next node of a single row.
fn add_predictions(trees: &[Tree], rows: &[f32], cols: usize, out: &mut [f32]) {
    const BLOCK: usize = 64;
    for (out, rows) in out.chunks_mut(BLOCK).zip(rows.chunks(BLOCK * cols)) {
        for tree in trees {
            let mut at = [0u32; BLOCK];
            let mut moving = true;
            while moving {
                moving = false;
                for (at, row) in at.iter_mut().zip(rows.chunks_exact(cols)) {
                    let node = &tree.nodes[*at as usize];
                    let v = row[node.feature as usize];
                    let goes_left = (v < node.threshold) | (node.missing_left & v.is_nan());
                    let next = node.left + u32::from(!goes_left);
                    *at = if node.left == 0 { *at } else { next };
                    moving |= node.left != 0;
                }
            }
            for (f, at) in out.iter_mut().zip(at) {
                *f += tree.nodes[at as usize].value;
            }
        }
    }
}

/// A threshold between two neighbouring values: their midpoint, unless rounding puts it on
/// the lower one, which has to go left.
fn between(low: f32, high: f32) -> f32 {
    let middle = 0.5 * (low + high);
    if middle == low { high } else { middle }
}

/// SplitMix64 (Steele, Lea and Flood, 2014).
struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// An integer below n (Lemire's multiply-shift; its bias is negligible for n < 2^32).
    fn below(&mut self, n: usize) -> usize {
        ((u128::from(self.next()) * n as u128) >> 64) as usize
    }
}

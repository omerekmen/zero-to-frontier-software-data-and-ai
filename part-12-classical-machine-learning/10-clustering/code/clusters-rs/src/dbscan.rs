//! DBSCAN (Ester, Kriegel, Sander and Xu, 1996) with a k-d tree for the neighbours.

use crate::{Points, squared_distance};

const LEAF: usize = 16;

/// The points sorted so that every node of the tree is a range of positions: a node splits at
/// its middle position, on the coordinate with the widest spread.
pub struct KdTree {
    sorted: Points,
    order: Vec<u32>,
    /// For a node with the middle position m: the coordinate and the value that split it.
    splits: Vec<(u32, f64)>,
}

impl KdTree {
    pub fn new(x: &Points) -> Self {
        let mut order: Vec<u32> = (0..x.len() as u32).collect();
        let mut splits = vec![(0, 0.0); x.len()];
        split(x, &mut order, &mut splits);
        let data = order
            .iter()
            .flat_map(|&i| x.row(i as usize))
            .copied()
            .collect();
        Self {
            sorted: Points::new(data, x.dims),
            order,
            splits,
        }
    }

    /// Adds the points within the distance `eps` of `q` to `found`.
    pub fn within(&self, q: &[f64], eps: f64, found: &mut Vec<u32>) {
        self.search(0, self.order.len(), q, eps * eps, found);
    }

    fn search(&self, from: usize, to: usize, q: &[f64], eps2: f64, found: &mut Vec<u32>) {
        if to - from <= LEAF {
            let near = (from..to).filter(|&i| squared_distance(self.sorted.row(i), q) <= eps2);
            found.extend(near.map(|i| self.order[i]));
            return;
        }
        let middle = from.midpoint(to);
        let (coordinate, value) = self.splits[middle];
        let side = q[coordinate as usize] - value;
        if side <= 0.0 || side * side <= eps2 {
            self.search(from, middle, q, eps2, found);
        }
        if side >= 0.0 || side * side <= eps2 {
            self.search(middle, to, q, eps2, found);
        }
    }
}

fn split(x: &Points, order: &mut [u32], splits: &mut [(u32, f64)]) {
    if order.len() <= LEAF {
        return;
    }
    let spread = |c: usize| {
        let values = order.iter().map(|&i| x.row(i as usize)[c]);
        let (low, high) = values.fold((f64::INFINITY, f64::NEG_INFINITY), |(l, h), v| {
            (l.min(v), h.max(v))
        });
        high - low
    };
    let c = (0..x.dims)
        .max_by(|&a, &b| spread(a).total_cmp(&spread(b)))
        .expect("a coordinate");
    let value = |i: u32| x.row(i as usize)[c];
    let middle = order.len() / 2;
    order.select_nth_unstable_by(middle, |&a, &b| value(a).total_cmp(&value(b)));
    splits[middle] = (c as u32, value(order[middle]));
    let ((left, right), (left_splits, right_splits)) =
        (order.split_at_mut(middle), splits.split_at_mut(middle));
    split(x, left, left_splits);
    split(x, right, right_splits);
}

/// The cluster of every point, or None for noise, and whether it is a core point: one with at
/// least `min_points` points within `eps`, itself included.
pub fn dbscan(x: &Points, eps: f64, min_points: usize) -> (Vec<Option<u32>>, Vec<bool>) {
    let tree = KdTree::new(x);
    let (mut labels, mut core) = (vec![None; x.len()], vec![false; x.len()]);
    let mut seen = vec![false; x.len()];
    let (mut found, mut stack, mut clusters) = (Vec::new(), Vec::new(), 0);
    for start in 0..x.len() as u32 {
        stack.push(start);
        while let Some(i) = stack.pop().map(|i| i as usize) {
            if std::mem::replace(&mut seen[i], true) {
                continue;
            }
            found.clear();
            tree.within(x.row(i), eps, &mut found);
            core[i] = found.len() >= min_points;
            if core[i] {
                labels[i] = Some(clusters);
                for &j in &found {
                    if labels[j as usize].is_none() {
                        labels[j as usize] = Some(clusters);
                        stack.push(j);
                    }
                }
            }
        }
        clusters += u32::from(core[start as usize] && labels[start as usize] == Some(clusters));
    }
    (labels, core)
}

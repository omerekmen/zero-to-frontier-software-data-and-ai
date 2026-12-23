//! t-SNE with the approximation of Barnes and Hut (van der Maaten, 2014): the attraction acts
//! between neighbours only, and the repulsion of a far group of points is that of its centre.

use crate::{Matrix, share};
use std::{cmp::Ordering, collections::BinaryHeap, thread};

type Point = [f64; 2];

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Neighbour {
    pub d2: f64,
    pub index: usize,
}

impl Eq for Neighbour {}

impl PartialOrd for Neighbour {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for Neighbour {
    fn cmp(&self, other: &Self) -> Ordering {
        self.d2
            .total_cmp(&other.d2)
            .then(self.index.cmp(&other.index))
    }
}

/// The k nearest points of point i, by comparing it with all others. A sum of squares is given
/// up once it exceeds the worst neighbour so far: after PCA the first features hold most of it.
pub fn nearest(x: &Matrix, i: usize, k: usize) -> Vec<Neighbour> {
    let (point, mut heap) = (x.row(i), BinaryHeap::with_capacity(k + 1));
    let mut worst = f64::INFINITY;
    for (index, other) in x.iter().enumerate().filter(|&(j, _)| j != i) {
        let mut d2 = 0.0;
        for (a, b) in point.chunks(8).zip(other.chunks(8)) {
            d2 += a.iter().zip(b).map(|(a, b)| (a - b) * (a - b)).sum::<f64>();
            if d2 >= worst {
                break;
            }
        }
        if d2 < worst {
            heap.push(Neighbour { d2, index });
            if heap.len() > k {
                heap.pop();
            }
            if heap.len() == k {
                worst = heap.peek().map_or(worst, |n| n.d2);
            }
        }
    }
    heap.into_sorted_vec()
}

/// Shares of the neighbours that count as `perplexity` many: a binary search on the bandwidth.
fn shares(near: &[Neighbour], perplexity: f64) -> Vec<f64> {
    let (mut low, mut high, mut beta) = (0.0, f64::INFINITY, 1.0);
    let mut p = Vec::new();
    for _ in 0..100 {
        p = near
            .iter()
            .map(|n| (-beta * (n.d2 - near[0].d2)).exp())
            .collect();
        let sum: f64 = p.iter().sum();
        p.iter_mut().for_each(|p| *p /= sum);
        let logs = p.iter().filter(|&&p| p > 0.0).map(|p| -p * p.ln());
        let entropy: f64 = logs.sum();
        if (entropy - perplexity.ln()).abs() < 1e-10 {
            break;
        }
        if entropy > perplexity.ln() {
            low = beta
        } else {
            high = beta
        }
        beta = if high.is_finite() {
            (low + high) / 2.0
        } else {
            2.0 * beta
        };
    }
    p
}

/// The joint probabilities p_ij, for every point i the pairs (j, p_ij).
pub struct Affinities(pub Vec<Vec<(usize, f64)>>);

impl Affinities {
    pub fn new(x: &Matrix, perplexity: f64, threads: usize) -> Self {
        let n = x.rows();
        let k = (3.0 * perplexity) as usize + 1;
        let near = in_parallel(n, threads, |i| {
            let near = nearest(x, i, k.min(n - 1));
            let shares = shares(&near, perplexity);
            near.iter()
                .zip(shares)
                .map(|(n, p)| (n.index, p))
                .collect::<Vec<_>>()
        });
        let mut joint = vec![Vec::new(); n];
        for (i, row) in near.iter().enumerate() {
            for &(j, p) in row {
                joint[i].push((j, p / (2 * n) as f64));
                joint[j].push((i, p / (2 * n) as f64));
            }
        }
        for row in &mut joint {
            row.sort_by_key(|&(j, _)| j);
            row.dedup_by(|b, a| {
                a.0 == b.0 && {
                    a.1 += b.1;
                    true
                }
            });
        }
        Self(joint)
    }
}

/// A square of the map: the centre and the number of its points, and the place of the next
/// cell that is not a part of it. The parts of a cell follow it directly.
struct Cell {
    centre: Point,
    count: f64,
    width2: f64,
    next: usize,
}

struct Tree(Vec<Cell>);

impl Tree {
    fn new(mut points: Vec<Point>) -> Self {
        let bounds = |axis: usize| {
            let values = || points.iter().map(|p| p[axis]);
            (
                values().fold(f64::INFINITY, f64::min),
                values().fold(f64::NEG_INFINITY, f64::max),
            )
        };
        let ((left, right), (bottom, up)) = (bounds(0), bounds(1));
        let mut tree = Self(Vec::with_capacity(2 * points.len()));
        tree.fill(
            &mut points,
            [left, bottom],
            (right - left).max(up - bottom) * 1.000_001,
        );
        tree
    }

    /// Adds a cell and divides it into quarters, until a cell holds a single point, or several
    /// at the same place.
    fn fill(&mut self, points: &mut [Point], [x, y]: Point, width: f64) {
        let (at, count) = (self.0.len(), points.len() as f64);
        let sum = points
            .iter()
            .fold([0.0; 2], |s, p| [s[0] + p[0], s[1] + p[1]]);
        let centre = sum.map(|s| s / count);
        let single = points.len() == 1 || width < 1e-12;
        let width2 = if single { 0.0 } else { width * width };
        self.0.push(Cell {
            centre,
            count,
            width2,
            next: at + 1,
        });
        if single {
            return;
        }
        let half = width / 2.0;
        let middle = split(points, 1, y + half);
        let (below, above) = points.split_at_mut(middle);
        for (row, y) in [(below, y), (above, y + half)] {
            let middle = split(row, 0, x + half);
            let (left, right) = row.split_at_mut(middle);
            for (part, x) in [(left, x), (right, x + half)] {
                if !part.is_empty() {
                    self.fill(part, [x, y], half);
                }
            }
        }
        self.0[at].next = self.0.len();
    }

    /// The repulsion that acts on p, and the sum of Student's t over all other points.
    fn repulsion(&self, p: Point, theta: f64) -> (Point, f64) {
        let (mut force, mut sum) = ([0.0; 2], -1.0); // the point itself adds 1 below
        let mut at = 0;
        while let Some(cell) = self.0.get(at) {
            let d = [p[0] - cell.centre[0], p[1] - cell.centre[1]];
            let d2 = d[0] * d[0] + d[1] * d[1];
            if cell.width2 <= theta * theta * d2 {
                let t = 1.0 / (1.0 + d2);
                sum += cell.count * t;
                force[0] += cell.count * t * t * d[0];
                force[1] += cell.count * t * t * d[1];
                at = cell.next;
            } else {
                at += 1;
            }
        }
        (force, sum)
    }
}

/// Moves the points with a smaller coordinate to the front and returns their number.
fn split(points: &mut [Point], axis: usize, value: f64) -> usize {
    let mut front = 0;
    for i in 0..points.len() {
        if points[i][axis] < value {
            points.swap(i, front);
            front += 1;
        }
    }
    front
}

pub struct Settings {
    pub steps: usize,
    /// 0 compares all points; a cell counts as one point if its width is less than theta times
    /// its distance.
    pub theta: f64,
    pub threads: usize,
}

/// The gradient of KL(P || Q), with an attraction that is `strength` times too strong.
pub fn gradient(y: &[Point], p: &Affinities, strength: f64, set: &Settings) -> Vec<Point> {
    let tree = Tree::new(y.to_vec());
    let parts = in_parallel(y.len(), set.threads, |i| {
        let mut pull = [0.0; 2];
        for &(j, p) in &p.0[i] {
            let d = [y[i][0] - y[j][0], y[i][1] - y[j][1]];
            let t = p / (1.0 + d[0] * d[0] + d[1] * d[1]);
            pull = [pull[0] + t * d[0], pull[1] + t * d[1]];
        }
        (pull, tree.repulsion(y[i], set.theta))
    });
    let total: f64 = parts.iter().map(|(_, (_, sum))| sum).sum();
    let force = |(pull, (push, _)): (Point, (Point, f64))| {
        [0, 1].map(|a| 4.0 * (strength * pull[a] - push[a] / total))
    };
    parts.into_iter().map(force).collect()
}

/// The divergence KL(P || Q).
pub fn divergence(y: &[Point], p: &Affinities, set: &Settings) -> f64 {
    let tree = Tree::new(y.to_vec());
    let sums = in_parallel(y.len(), set.threads, |i| tree.repulsion(y[i], set.theta).1);
    let total: f64 = sums.iter().sum();
    let pairs =
        p.0.iter()
            .enumerate()
            .flat_map(|(i, row)| row.iter().map(move |r| (i, r)));
    let loss = pairs.map(|(i, &(j, p))| {
        let d2 = (y[i][0] - y[j][0]).powi(2) + (y[i][1] - y[j][1]).powi(2);
        p * (p * total * (1.0 + d2)).ln()
    });
    loss.sum()
}

/// Gradient descent with momentum and a gain for every coordinate, from the places `y`.
pub fn fit(p: &Affinities, mut y: Vec<Point>, set: &Settings) -> Vec<Point> {
    const EARLY: usize = 250;
    let rate = (y.len() as f64 / 48.0).max(50.0);
    let mut state = vec![[(0.0, 1.0); 2]; y.len()];
    for step in 0..set.steps {
        let (strength, momentum) = if step < EARLY {
            (12.0, 0.5)
        } else {
            (1.0, 0.8)
        };
        if step == EARLY {
            state.fill([(0.0, 1.0); 2]);
        }
        let g = gradient(&y, p, strength, set);
        for ((y, state), g) in y.iter_mut().zip(&mut state).zip(&g) {
            for ((y, (update, gain)), g) in y.iter_mut().zip(state).zip(g) {
                let turned = *update * g < 0.0;
                *gain = if turned {
                    *gain + 0.2
                } else {
                    f64::max(*gain * 0.8, 0.01)
                };
                *update = momentum * *update - rate * *gain * g;
                *y += *update;
            }
        }
    }
    y
}

/// Calls `f` for every number below n on several threads; the results stay in order.
pub fn in_parallel<T: Send>(n: usize, threads: usize, f: impl Fn(usize) -> T + Sync) -> Vec<T> {
    let work = |rows: std::ops::Range<usize>| rows.map(&f).collect::<Vec<_>>();
    thread::scope(|scope| {
        let parts = share(n, threads)
            .into_iter()
            .map(|rows| scope.spawn(|| work(rows)));
        let parts: Vec<_> = parts.collect();
        parts
            .into_iter()
            .flat_map(|part| part.join().unwrap())
            .collect()
    })
}

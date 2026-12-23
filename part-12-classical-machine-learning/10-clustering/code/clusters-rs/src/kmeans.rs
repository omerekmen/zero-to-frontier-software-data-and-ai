//! k-means++ and Lloyd's algorithm, with Hamerly's bounds (2010): the same clusters from a
//! small part of the distances.

use crate::{Points, Rng, squared_distance};
use std::thread;

#[derive(Debug)]
pub struct Clustering {
    pub centres: Points,
    pub labels: Vec<u32>,
    pub cost: f64,
    pub rounds: usize,
    /// How many distances from a point to a centre were computed.
    pub distances: usize,
}

/// Each new centre is a point drawn with probability proportional to its squared distance from
/// the nearest centre so far; of `tries` draws, the one that lowers the cost most is kept.
pub fn plus_plus(x: &Points, k: usize, tries: usize, rng: &mut Rng) -> Points {
    let first = (rng.uniform() * x.len() as f64) as usize;
    let mut centres = Points::new(x.row(first).to_vec(), x.dims);
    let mut nearest: Vec<f64> = x
        .rows()
        .map(|row| squared_distance(row, x.row(first)))
        .collect();
    while centres.len() < k {
        let mut sum = 0.0;
        let sums: Vec<f64> = nearest
            .iter()
            .map(|d| {
                sum += d;
                sum
            })
            .collect();
        let (_, pick, after) = (0..tries)
            .map(|_| {
                let target = rng.uniform() * sum;
                let pick = sums.partition_point(|&s| s <= target).min(x.len() - 1);
                let new = x.rows().map(|row| squared_distance(row, x.row(pick)));
                let after: Vec<f64> = new.zip(&nearest).map(|(d, &old)| d.min(old)).collect();
                (after.iter().sum::<f64>(), pick, after)
            })
            .min_by(|a, b| a.0.total_cmp(&b.0))
            .expect("at least one try");
        centres.data.extend_from_slice(x.row(pick));
        nearest = after;
    }
    centres
}

/// What we know of a point: its cluster, an upper bound on the distance to its own centre and a
/// lower bound on the distance to every other centre.
#[derive(Clone, Copy)]
struct Known {
    label: u32,
    upper: f64,
    lower: f64,
}

/// How far the centres moved in the last round, and how close they are to each other.
struct Movement {
    each: Vec<f64>,
    largest: f64,
    /// Half the distance from each centre to the nearest other centre.
    half_gap: Vec<f64>,
}

/// What one thread found: the sums and sizes of the clusters in its share of the points.
struct Tally {
    sums: Vec<f64>,
    counts: Vec<usize>,
    changed: bool,
    distances: usize,
}

/// Lloyd's algorithm from the given centres until no point changes its cluster. With `skip`, a
/// point keeps its cluster without a look at the centres when the bounds prove that no other
/// centre can be nearer. A cluster that loses all its points keeps its centre.
pub fn fit(x: &Points, start: &Points, skip: bool, threads: usize) -> Clustering {
    let share = x.len().div_ceil(threads);
    let unknown = Known {
        label: u32::MAX,
        upper: f64::INFINITY,
        lower: 0.0,
    };
    let mut known = vec![unknown; x.len()];
    let mut centres = start.clone();
    let mut movement = movement(&centres, &centres);
    let (mut rounds, mut distances) = (0, 0);
    loop {
        rounds += 1;
        let tallies: Vec<Tally> = thread::scope(|scope| {
            let shares = x.data.chunks(share * x.dims).zip(known.chunks_mut(share));
            let workers: Vec<_> = shares
                .map(|(rows, known)| scope.spawn(|| assign(rows, known, &centres, &movement, skip)))
                .collect();
            workers
                .into_iter()
                .map(|w| w.join().expect("no panic"))
                .collect()
        });
        distances += tallies.iter().map(|t| t.distances).sum::<usize>();
        if !tallies.iter().any(|t| t.changed) {
            break;
        }
        let old = centres.clone();
        for (c, centre) in centres.data.chunks_exact_mut(x.dims).enumerate() {
            let count: usize = tallies.iter().map(|t| t.counts[c]).sum();
            for (j, value) in centre.iter_mut().enumerate().filter(|_| count > 0) {
                *value = tallies.iter().map(|t| t.sums[c * x.dims + j]).sum::<f64>() / count as f64;
            }
        }
        movement = self::movement(&old, &centres);
    }
    let labels: Vec<u32> = known.iter().map(|p| p.label).collect();
    let own = x
        .rows()
        .zip(&labels)
        .map(|(row, &c)| squared_distance(row, centres.row(c as usize)));
    Clustering {
        cost: own.sum(),
        centres,
        labels,
        rounds,
        distances,
    }
}

fn movement(old: &Points, new: &Points) -> Movement {
    let each: Vec<f64> = old
        .rows()
        .zip(new.rows())
        .map(|(a, b)| squared_distance(a, b).sqrt())
        .collect();
    let nearest = |i: usize| {
        let others = new.rows().enumerate().filter(move |&(j, _)| j != i);
        others
            .map(|(_, c)| squared_distance(new.row(i), c))
            .fold(f64::INFINITY, f64::min)
    };
    Movement {
        largest: each.iter().copied().fold(0.0, f64::max),
        half_gap: (0..new.len()).map(|i| nearest(i).sqrt() / 2.0).collect(),
        each,
    }
}

fn assign(rows: &[f64], known: &mut [Known], centres: &Points, m: &Movement, skip: bool) -> Tally {
    let dims = centres.dims;
    let mut tally = Tally {
        sums: vec![0.0; centres.data.len()],
        counts: vec![0; centres.len()],
        changed: false,
        distances: 0,
    };
    for (row, p) in rows.chunks_exact(dims).zip(known) {
        let mut own = p.label as usize;
        let mut sure = false;
        if skip && p.label != u32::MAX {
            p.upper += m.each[own];
            p.lower -= m.largest;
            let far = p.lower.max(m.half_gap[own]);
            if p.upper > far {
                p.upper = squared_distance(row, centres.row(own)).sqrt();
                tally.distances += 1;
            }
            sure = p.upper <= far;
        }
        if !sure {
            let (mut best, mut second) = ((f64::INFINITY, 0), f64::INFINITY);
            for (c, centre) in centres.rows().enumerate() {
                let d = squared_distance(row, centre);
                if d < best.0 {
                    second = best.0;
                    best = (d, c);
                } else if d < second {
                    second = d;
                }
            }
            tally.distances += centres.len();
            tally.changed |= best.1 != own;
            own = best.1;
            *p = Known {
                label: own as u32,
                upper: best.0.sqrt(),
                lower: second.sqrt(),
            };
        }
        tally.counts[own] += 1;
        for (sum, value) in tally.sums[own * dims..][..dims].iter_mut().zip(row) {
            *sum += value;
        }
    }
    tally
}

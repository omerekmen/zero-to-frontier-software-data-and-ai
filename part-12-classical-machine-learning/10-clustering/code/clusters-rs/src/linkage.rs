//! Hierarchical clustering by the nearest-neighbour chain: from a table of distances for four
//! linkages, or from the means of the clusters for Ward's; and single linkage by way of the
//! minimum spanning tree.

use crate::{Points, squared_distance};

/// What the chain works on: numbered clusters that have distances and can be merged.
trait Clusters {
    fn distance(&self, a: usize, b: usize) -> f64;
    /// Puts the union of `a` and `b` in the place of `b`; `others` are all the other clusters.
    fn merge(&mut self, a: usize, b: usize, others: impl Iterator<Item = usize>);
}

/// Two clusters become one: 0 to n - 1 are the points, n + t is the result of merge t.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Merge {
    pub clusters: (usize, usize),
    pub height: f64,
    pub size: usize,
}

/// Goes from a cluster to its nearest one, to the nearest of that, and so on until two are each
/// other's nearest; merges them and goes on from the cluster before them.
fn chain(mut clusters: impl Clusters, n: usize) -> Vec<(usize, usize, f64)> {
    let mut alive: Vec<usize> = (0..n).collect();
    let mut chain: Vec<usize> = Vec::new();
    let mut merges = Vec::with_capacity(n.saturating_sub(1));
    while alive.len() > 1 {
        if chain.is_empty() {
            chain.push(alive[0]);
        }
        let a = chain[chain.len() - 1];
        let before = chain.len().checked_sub(2).map(|i| chain[i]);
        // On a tie the previous cluster of the chain wins, so that the chain ends.
        let mut best = before.map_or((f64::INFINITY, a), |b| (clusters.distance(a, b), b));
        for &c in alive.iter().filter(|&&c| c != a) {
            let distance = clusters.distance(a, c);
            if distance < best.0 {
                best = (distance, c);
            }
        }
        let (height, b) = best;
        if before == Some(b) {
            chain.truncate(chain.len() - 2);
            merges.push((a, b, height));
            alive.remove(alive.binary_search(&a).expect("a is alive"));
            clusters.merge(a, b, alive.iter().copied().filter(|&c| c != b));
        } else {
            chain.push(b);
        }
    }
    merges
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Linkage {
    Single,
    Complete,
    Average,
    Ward,
}

/// The distance of every pair once, row by row above the diagonal; squared for Ward's linkage.
struct Table {
    data: Vec<f64>,
    size: Vec<f64>,
    linkage: Linkage,
}

impl Table {
    fn at(&self, a: usize, b: usize) -> usize {
        let (i, j) = (a.min(b), a.max(b));
        i * (2 * self.size.len() - i - 1) / 2 + j - i - 1
    }
}

impl Clusters for Table {
    fn distance(&self, a: usize, b: usize) -> f64 {
        self.data[self.at(a, b)]
    }

    /// The update of Lance and Williams (1967).
    fn merge(&mut self, a: usize, b: usize, others: impl Iterator<Item = usize>) {
        let (na, nb, height) = (self.size[a], self.size[b], self.distance(a, b));
        for c in others {
            let (da, db, nc) = (self.distance(a, c), self.distance(b, c), self.size[c]);
            let at = self.at(b, c);
            self.data[at] = match self.linkage {
                Linkage::Single => da.min(db),
                Linkage::Complete => da.max(db),
                Linkage::Average => (na * da + nb * db) / (na + nb),
                Linkage::Ward => ((na + nc) * da + (nb + nc) * db - nc * height) / (na + nb + nc),
            };
        }
        self.size[b] += na;
    }
}

/// The means and sizes of the clusters: all that Ward's linkage needs.
struct Means {
    centres: Points,
    size: Vec<f64>,
}

impl Clusters for Means {
    fn distance(&self, a: usize, b: usize) -> f64 {
        let weight = self.size[a] * self.size[b] / (self.size[a] + self.size[b]);
        2.0 * weight * squared_distance(self.centres.row(a), self.centres.row(b))
    }

    fn merge(&mut self, a: usize, b: usize, _: impl Iterator<Item = usize>) {
        let (na, nb, dims) = (self.size[a], self.size[b], self.centres.dims);
        for j in 0..dims {
            let mean = (na * self.centres.data[a * dims + j]
                + nb * self.centres.data[b * dims + j])
                / (na + nb);
            self.centres.data[b * dims + j] = mean;
        }
        self.size[b] += na;
    }
}

/// All n - 1 merges, lowest first, from a table of n (n - 1) / 2 distances.
pub fn cluster(x: &Points, linkage: Linkage) -> Vec<Merge> {
    let n = x.len();
    let squared =
        (0..n).flat_map(|i| (i + 1..n).map(move |j| squared_distance(x.row(i), x.row(j))));
    if linkage == Linkage::Ward {
        let table = Table {
            data: squared.collect(),
            size: vec![1.0; n],
            linkage,
        };
        return roots(chain(table, n));
    }
    let table = Table {
        data: squared.map(f64::sqrt).collect(),
        size: vec![1.0; n],
        linkage,
    };
    dendrogram(chain(table, n))
}

/// Ward's linkage without the table: memory for n means, not for n squared distances.
pub fn ward(x: &Points) -> Vec<Merge> {
    roots(chain(
        Means {
            centres: x.clone(),
            size: vec![1.0; x.len()],
        },
        x.len(),
    ))
}

fn roots(merges: Vec<(usize, usize, f64)>) -> Vec<Merge> {
    dendrogram(
        merges
            .into_iter()
            .map(|(a, b, squared)| (a, b, squared.sqrt()))
            .collect(),
    )
}

/// Prim's algorithm: the edges of a minimum spanning tree, which are the merges of single
/// linkage. Grows a tree from point 0, always by the shortest edge that leaves it.
pub fn spanning_tree(x: &Points) -> Vec<(usize, usize, f64)> {
    let mut rows = x.data[x.dims..].to_vec();
    let mut left: Vec<(f64, usize, usize)> = (1..x.len()).map(|i| (f64::INFINITY, 0, i)).collect();
    let mut edges = Vec::with_capacity(left.len());
    let mut new = 0;
    while !left.is_empty() {
        let mut best = (f64::INFINITY, 0);
        for (at, (row, (nearest, via, _))) in rows.chunks_exact(x.dims).zip(&mut left).enumerate() {
            let distance = squared_distance(x.row(new), row);
            if distance < *nearest {
                (*nearest, *via) = (distance, new);
            }
            if *nearest < best.0 {
                best = (*nearest, at);
            }
        }
        let (squared, via, i) = left.swap_remove(best.1);
        rows.copy_within(left.len() * x.dims.., best.1 * x.dims);
        rows.truncate(left.len() * x.dims);
        edges.push((via, i, squared.sqrt()));
        new = i;
    }
    edges
}

/// Sorts merges of points by height and gives the clusters their numbers.
pub fn dendrogram(mut merges: Vec<(usize, usize, f64)>) -> Vec<Merge> {
    merges.sort_by(|a, b| a.2.total_cmp(&b.2));
    let n = merges.len() + 1;
    let mut parent: Vec<usize> = (0..2 * n).collect();
    let mut sizes = vec![1; n];
    let number = |(a, b, height)| {
        let (a, b) = (root(&mut parent, a), root(&mut parent, b));
        (parent[a], parent[b]) = (sizes.len(), sizes.len());
        let size = sizes[a] + sizes[b];
        sizes.push(size);
        Merge {
            clusters: (a.min(b), a.max(b)),
            height,
            size,
        }
    };
    merges.into_iter().map(number).collect()
}

/// The k clusters that are left before the last k - 1 merges, numbered by their first point.
pub fn cut(merges: &[Merge], k: usize) -> Vec<u32> {
    let n = merges.len() + 1;
    let mut parent: Vec<usize> = (0..2 * n).collect();
    for (t, merge) in merges[..n - k].iter().enumerate() {
        (parent[merge.clusters.0], parent[merge.clusters.1]) = (n + t, n + t);
    }
    let (mut number, mut next) = (vec![None; 2 * n], 0..);
    let mut label =
        |i| *number[root(&mut parent, i)].get_or_insert_with(|| next.next().expect("enough"));
    (0..n).map(&mut label).collect()
}

fn root(parent: &mut [usize], mut i: usize) -> usize {
    while parent[i] != i {
        parent[i] = parent[parent[i]];
        i = parent[i];
    }
    i
}

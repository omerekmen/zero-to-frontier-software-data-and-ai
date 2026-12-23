//! Clustering without dependencies: k-means with k-means++ and Hamerly's bounds, DBSCAN on a
//! k-d tree, and hierarchical clustering by the nearest-neighbour chain.

pub mod dbscan;
pub mod kmeans;
pub mod linkage;

/// Points in rows: `data` holds `dims` numbers for each point.
#[derive(Clone, Debug, PartialEq)]
pub struct Points {
    pub data: Vec<f64>,
    pub dims: usize,
}

impl Points {
    pub fn new(data: Vec<f64>, dims: usize) -> Self {
        assert!(dims > 0 && data.len().is_multiple_of(dims));
        Self { data, dims }
    }

    pub fn len(&self) -> usize {
        self.data.len() / self.dims
    }

    pub fn is_empty(&self) -> bool {
        self.data.is_empty()
    }

    pub fn row(&self, i: usize) -> &[f64] {
        &self.data[i * self.dims..][..self.dims]
    }

    pub fn rows(&self) -> impl ExactSizeIterator<Item = &[f64]> {
        self.data.chunks_exact(self.dims)
    }
}

/// Adds in four lanes, which lets the compiler use vector instructions.
pub fn squared_distance(a: &[f64], b: &[f64]) -> f64 {
    let ((a4, a), (b4, b)) = (a.as_chunks::<4>(), b.as_chunks::<4>());
    let mut lanes = [0.0; 4];
    for (a, b) in a4.iter().zip(b4) {
        for i in 0..4 {
            lanes[i] += (a[i] - b[i]).powi(2);
        }
    }
    let rest: f64 = a.iter().zip(b).map(|(a, b)| (a - b).powi(2)).sum();
    lanes.iter().sum::<f64>() + rest
}

/// Repeatable random numbers: SplitMix64.
pub struct Rng(pub u64);

impl Rng {
    /// Evenly distributed in 0..1.
    pub fn uniform(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }
}

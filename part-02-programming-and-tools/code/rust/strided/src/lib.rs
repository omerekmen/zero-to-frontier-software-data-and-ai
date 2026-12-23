//! Chapter 2.3: a strided view over a flat buffer, the way NumPy stores arrays.

/// A 2-D view: a flat slice plus a shape and strides counted in elements.
#[derive(Clone, Copy, Debug)]
pub struct View<'a> {
    data: &'a [f64],
    shape: (usize, usize),
    strides: (usize, usize),
}

impl<'a> View<'a> {
    /// A row-major (C-order) view of `data` with `rows` rows.
    pub fn row_major(data: &'a [f64], rows: usize, cols: usize) -> Self {
        assert_eq!(data.len(), rows * cols, "buffer does not match the shape");
        View {
            data,
            shape: (rows, cols),
            strides: (cols, 1),
        }
    }

    pub fn shape(&self) -> (usize, usize) {
        self.shape
    }

    pub fn strides(&self) -> (usize, usize) {
        self.strides
    }

    pub fn get(&self, i: usize, j: usize) -> f64 {
        assert!(i < self.shape.0 && j < self.shape.1, "index out of bounds");
        self.data[i * self.strides.0 + j * self.strides.1]
    }

    /// The transpose: swap shape and strides; no data is copied.
    pub fn t(&self) -> View<'a> {
        View {
            data: self.data,
            shape: (self.shape.1, self.shape.0),
            strides: (self.strides.1, self.strides.0),
        }
    }

    /// True when walking rows then columns visits the buffer in order.
    pub fn is_contiguous(&self) -> bool {
        self.strides == (self.shape.1, 1)
    }

    /// Copy into a new row-major buffer, like np.ascontiguousarray.
    pub fn to_contiguous(&self) -> Vec<f64> {
        let (rows, cols) = self.shape;
        let mut out = Vec::with_capacity(rows * cols);
        for i in 0..rows {
            for j in 0..cols {
                out.push(self.get(i, j));
            }
        }
        out
    }
}

/// Sum every element, row by row: the inner loop follows the last axis.
pub fn sum_row_order(v: &View) -> f64 {
    let (rows, cols) = v.shape();
    let mut total = 0.0;
    for i in 0..rows {
        for j in 0..cols {
            total += v.get(i, j);
        }
    }
    total
}

/// Sum every element, column by column: the inner loop jumps a whole row.
pub fn sum_col_order(v: &View) -> f64 {
    let (rows, cols) = v.shape();
    let mut total = 0.0;
    for j in 0..cols {
        for i in 0..rows {
            total += v.get(i, j);
        }
    }
    total
}

/// Sum of squares with one running total. Float addition is not associative,
/// so the compiler must keep this order: each addition waits for the last.
pub fn sum_squares(xs: &[f64]) -> f64 {
    xs.iter().map(|x| x * x).sum()
}

/// The same sum with eight independent totals, combined at the end. The
/// result can differ in the last bits, and the compiler can now use SIMD.
pub fn sum_squares_lanes(xs: &[f64]) -> f64 {
    let mut acc = [0.0f64; 8];
    let (chunks, tail) = xs.as_chunks::<8>(); // [f64; 8] blocks, then the leftover elements
    for c in chunks {
        for k in 0..8 {
            acc[k] += c[k] * c[k];
        }
    }
    acc.iter().sum::<f64>() + tail.iter().map(|x| x * x).sum::<f64>()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn twelve() -> Vec<f64> {
        (0..12).map(f64::from).collect()
    }

    #[test]
    fn strides_match_numpy() {
        let data = twelve();
        let m = View::row_major(&data, 3, 4);
        assert_eq!(m.strides(), (4, 1)); // NumPy reports (32, 8) bytes
        assert_eq!(m.t().strides(), (1, 4));
        assert_eq!(m.t().shape(), (4, 3));
    }

    #[test]
    fn transpose_reads_the_same_memory() {
        let data = twelve();
        let m = View::row_major(&data, 3, 4);
        for i in 0..3 {
            for j in 0..4 {
                assert_eq!(m.get(i, j), m.t().get(j, i));
            }
        }
        assert!(m.is_contiguous());
        assert!(!m.t().is_contiguous());
    }

    #[test]
    fn contiguous_copy_of_transpose() {
        let data = twelve();
        let t = View::row_major(&data, 3, 4).t().to_contiguous();
        assert_eq!(t, vec![0., 4., 8., 1., 5., 9., 2., 6., 10., 3., 7., 11.]);
    }

    #[test]
    fn both_orders_give_the_same_sum() {
        let data: Vec<f64> = (0..10_000).map(|k| (k % 97) as f64 * 0.5).collect();
        let v = View::row_major(&data, 100, 100);
        assert_eq!(sum_row_order(&v), sum_col_order(&v.t().t()));
        assert_eq!(sum_squares(&[1.0, 2.0, 3.0]), 14.0);
        let xs: Vec<f64> = (0..1003).map(|k| k as f64 / 7.0).collect();
        let (a, b) = (sum_squares(&xs), sum_squares_lanes(&xs));
        assert!((a - b).abs() <= 1e-12 * a, "{a} vs {b}");
    }

    #[test]
    #[should_panic(expected = "index out of bounds")]
    fn out_of_bounds_panics() {
        let data = twelve();
        View::row_major(&data, 3, 4).get(3, 0);
    }
}

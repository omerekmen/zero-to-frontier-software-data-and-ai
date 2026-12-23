//! Matrix multiplication C = A·B for n×n row-major matrices stored in slices.

/// The textbook loop order. The inner loop walks down a column of B, `n` floats apart.
pub fn ijk(a: &[f64], b: &[f64], c: &mut [f64], n: usize) {
    for i in 0..n {
        for j in 0..n {
            let mut s = 0.0;
            for k in 0..n {
                s += a[i * n + k] * b[k * n + j];
            }
            c[i * n + j] = s;
        }
    }
}

/// Same arithmetic, loops reordered: the inner loop walks along a row of B and a row of C.
pub fn ikj(a: &[f64], b: &[f64], c: &mut [f64], n: usize) {
    c.fill(0.0);
    for (a_row, c_row) in a.chunks_exact(n).zip(c.chunks_exact_mut(n)) {
        for (&a_ik, b_row) in a_row.iter().zip(b.chunks_exact(n)) {
            for (c_ij, &b_kj) in c_row.iter_mut().zip(b_row) {
                *c_ij += a_ik * b_kj;
            }
        }
    }
}

/// ikj on `t`×`t` tiles, so the part of B in use stays in cache while it is reused.
pub fn tiled(a: &[f64], b: &[f64], c: &mut [f64], n: usize, t: usize) {
    c.fill(0.0);
    for i0 in (0..n).step_by(t) {
        for k0 in (0..n).step_by(t) {
            for j0 in (0..n).step_by(t) {
                let (i1, k1, j1) = ((i0 + t).min(n), (k0 + t).min(n), (j0 + t).min(n));
                for i in i0..i1 {
                    let c_row = &mut c[i * n + j0..i * n + j1];
                    for k in k0..k1 {
                        let a_ik = a[i * n + k];
                        let b_row = &b[k * n + j0..k * n + j1];
                        for (c_ij, &b_kj) in c_row.iter_mut().zip(b_row) {
                            *c_ij += a_ik * b_kj;
                        }
                    }
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::rng::SplitMix64;

    #[test]
    fn loop_orders_agree() {
        let mut rng = SplitMix64::new(2);
        for n in [1, 5, 33, 64] {
            let a = rng.vec_f64(n * n);
            let b = rng.vec_f64(n * n);
            let (mut c1, mut c2, mut c3) = (vec![0.0; n * n], vec![0.0; n * n], vec![0.0; n * n]);
            ijk(&a, &b, &mut c1, n);
            ikj(&a, &b, &mut c2, n);
            tiled(&a, &b, &mut c3, n, 16);
            for ((x, y), z) in c1.iter().zip(&c2).zip(&c3) {
                assert!((x - y).abs() < 1e-12 && (x - z).abs() < 1e-12);
            }
        }
    }
}
